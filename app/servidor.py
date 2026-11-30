"""
Servidor HTTP do Analisador de Texto.

Usa só o http.server da biblioteca padrão do Python, sem Flask nem nada.
Rotas:
    GET  /              -> página web (static/index.html)
    POST /api/analisar  -> recebe {"texto": "..."} e devolve as estatísticas
    GET  /api/info      -> informações da máquina/container onde está rodando
    GET  /health        -> responde "ok" (checagem de saúde)
"""

import json
import os
import platform
import signal
import socket
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from analisador import analisar

PORTA = int(os.environ.get("PORT", "8080"))  # o Cloud Run define PORT sozinho
LIMITE_BYTES = 100_000  # textos maiores que ~100 KB são recusados (protege a memória)
PASTA_STATIC = Path(__file__).parent / "static"

# Identificação desta instância. Se a nuvem subir mais de uma cópia do
# container (escalonamento horizontal), cada uma terá um ID diferente.
INSTANCIA_ID = uuid.uuid4().hex[:8]
INICIADO_EM = time.time()
contador = {"requisicoes": 0}
trava = threading.Lock()


def _ler_arquivo(caminho):
    """Lê um arquivo do Linux (/proc, /sys). Em outro SO devolve None."""
    try:
        return Path(caminho).read_text().strip()
    except OSError:
        return None


def memoria_processo_mb():
    """Memória RAM (RSS) usada por este processo, lida do /proc no Linux."""
    status = _ler_arquivo("/proc/self/status")
    if status:
        for linha in status.splitlines():
            if linha.startswith("VmRSS:"):
                return round(int(linha.split()[1]) / 1024, 1)  # kB -> MB
    return None


def limite_memoria_container_mb():
    """Limite de memória imposto ao container pelo cgroup (v2 ou v1)."""
    valor = _ler_arquivo("/sys/fs/cgroup/memory.max") or _ler_arquivo(
        "/sys/fs/cgroup/memory/memory.limit_in_bytes"
    )
    if valor and valor.isdigit() and int(valor) < 1 << 50:
        return round(int(valor) / 1024 / 1024)
    return None  # "max" = sem limite, ou não é Linux


def limite_cpu_container():
    """Quantas CPUs o cgroup realmente deixa o container usar.

    O os.cpu_count() mostra os núcleos da máquina física inteira, mas o
    container só pode usar uma fatia dela. No cgroup v2 o arquivo cpu.max
    tem "cota período": "10000 100000" = 10% de uma CPU = 0,1 vCPU.
    """
    valor = _ler_arquivo("/sys/fs/cgroup/cpu.max")
    if valor:
        cota, periodo = valor.split()
        if cota != "max":
            return round(int(cota) / int(periodo), 2)
    return None


def plataforma():
    if os.environ.get("RENDER"):
        return "Render.com"
    if os.environ.get("K_SERVICE"):
        return "Google Cloud Run"
    return "local"


def em_container():
    if Path("/.dockerenv").exists() or plataforma() != "local":
        return True
    cgroup = _ler_arquivo("/proc/1/cgroup") or ""
    return any(p in cgroup for p in ("docker", "kubepods", "containerd"))


def modelo_cpu():
    """Nome do processador físico, lido do /proc/cpuinfo (só no Linux)."""
    info = _ler_arquivo("/proc/cpuinfo") or ""
    for linha in info.splitlines():
        if linha.startswith("model name"):
            return linha.split(":", 1)[1].strip()
    return platform.processor() or None


def defesas_execucao_especulativa():
    """Como o kernel está se defendendo do Spectre/Meltdown nesta máquina.

    O Linux publica um arquivo por vulnerabilidade de execução especulativa
    em /sys/devices/system/cpu/vulnerabilities/. Cada um diz se a CPU é
    afetada e qual mitigação está ligada (ex.: "Mitigation: Retpolines").
    """
    pasta = Path("/sys/devices/system/cpu/vulnerabilities")
    if not pasta.is_dir():
        return None
    return {f.name: _ler_arquivo(f) for f in sorted(pasta.iterdir())}


def info_sistema():
    return {
        "instancia": INSTANCIA_ID,
        "plataforma": plataforma(),
        "hostname": socket.gethostname(),
        "arquitetura": platform.machine(),  # x86_64 ou aarch64 (ARM)
        "modelo_cpu": modelo_cpu(),
        # No container, este é o kernel do HOST (ele é compartilhado).
        "sistema": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "cpus_da_maquina": os.cpu_count(),
        "limite_cpu_container": limite_cpu_container(),
        "memoria_processo_mb": memoria_processo_mb(),
        "limite_memoria_container_mb": limite_memoria_container_mb(),
        "em_container": em_container(),
        "uptime_segundos": round(time.time() - INICIADO_EM),
        "requisicoes_atendidas": contador["requisicoes"],
        "defesas_execucao_especulativa": defesas_execucao_especulativa(),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "AnalisadorTexto/1.0"

    def _responder(self, status, corpo, tipo="application/json; charset=utf-8"):
        if isinstance(corpo, (dict, list)):
            corpo = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        elif isinstance(corpo, str):
            corpo = corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Instancia", INSTANCIA_ID)
        self.end_headers()
        self.wfile.write(corpo)

    def _contar(self):
        with trava:  # várias threads atendem ao mesmo tempo
            contador["requisicoes"] += 1

    def do_GET(self):
        self._contar()
        rota = self.path.split("?")[0]
        if rota in ("/", "/index.html"):
            html = (PASTA_STATIC / "index.html").read_bytes()
            self._responder(200, html, "text/html; charset=utf-8")
        elif rota == "/api/info":
            self._responder(200, info_sistema())
        elif rota == "/health":
            self._responder(200, "ok", "text/plain; charset=utf-8")
        else:
            self._responder(404, {"erro": "rota não encontrada"})

    def do_POST(self):
        self._contar()
        if self.path.split("?")[0] != "/api/analisar":
            self._responder(404, {"erro": "rota não encontrada"})
            return

        tamanho = int(self.headers.get("Content-Length") or 0)
        if tamanho > LIMITE_BYTES:
            self._responder(413, {"erro": f"texto maior que {LIMITE_BYTES} bytes"})
            return

        bruto = self.rfile.read(tamanho) or b"{}"
        try:
            corpo = bruto.decode("utf-8")
        except UnicodeDecodeError:
            corpo = bruto.decode("latin-1")  # terminal do Windows às vezes manda assim
        try:
            dados = json.loads(corpo)
            texto = dados.get("texto", "")
            if not isinstance(texto, str):
                raise ValueError
        except (ValueError, AttributeError):
            self._responder(400, {"erro": 'envie um JSON assim: {"texto": "..."}'})
            return

        resultado = analisar(texto)
        resultado["instancia"] = INSTANCIA_ID
        self._responder(200, resultado)

    def log_message(self, formato, *args):
        # Log enxuto em uma linha; o Cloud Run junta tudo que vai pro stdout.
        print(f"[{INSTANCIA_ID}] {self.address_string()} {formato % args}", flush=True)


class Servidor(ThreadingHTTPServer):
    # Uma thread por conexão. Como a app é limitada por I/O (esperando rede),
    # threads resolvem bem: enquanto uma espera, outra usa a CPU.
    daemon_threads = True
    # Fila de conexões esperando para serem aceitas. O padrão é só 5, o que
    # derrubava conexões com 100 usuários simultâneos no teste de carga.
    request_queue_size = 128


def main():
    servidor = Servidor(("0.0.0.0", PORTA), Handler)

    # Quando a nuvem desliga o container ela manda SIGTERM.
    # Aqui a gente fecha o servidor direitinho em vez de morrer no meio.
    def desligar(*_):
        print("SIGTERM recebido, encerrando...", flush=True)
        threading.Thread(target=servidor.shutdown).start()

    signal.signal(signal.SIGTERM, desligar)

    print(f"Analisador rodando em http://localhost:{PORTA} (instância {INSTANCIA_ID})", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    servidor.server_close()


if __name__ == "__main__":
    main()
