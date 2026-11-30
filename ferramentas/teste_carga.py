"""
Teste de carga simples: simula N usuários usando a aplicação ao mesmo tempo.

Serve pra responder na prática a pergunta "e se fossem 100 usuários?".
Só usa biblioteca padrão.

Uso:
    python ferramentas/teste_carga.py <URL> [usuarios] [requisicoes_por_usuario]

Exemplos:
    python ferramentas/teste_carga.py http://localhost:8080
    python ferramentas/teste_carga.py https://SUA-URL.run.app 100 5
"""

import json
import statistics
import sys
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

TEXTO = (
    "A computação em nuvem é ótima para publicar aplicações pequenas. "
    "O container sobe rápido e o custo é baixo. "
) * 20


def uma_requisicao(url):
    corpo = json.dumps({"texto": TEXTO}).encode("utf-8")
    req = urllib.request.Request(
        url.rstrip("/") + "/api/analisar",
        data=corpo,
        headers={"Content-Type": "application/json"},
    )
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            dados = json.loads(r.read())
        total_ms = (time.perf_counter() - inicio) * 1000
        return True, total_ms, dados["tempo_processamento_ms"], dados.get("instancia")
    except Exception:
        return False, (time.perf_counter() - inicio) * 1000, 0, None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    url = sys.argv[1]
    usuarios = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    por_usuario = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    total = usuarios * por_usuario

    print(f"Disparando {total} requisições ({usuarios} usuários simultâneos) em {url} ...")
    inicio = time.perf_counter()
    with ThreadPoolExecutor(max_workers=usuarios) as pool:
        resultados = list(pool.map(lambda _: uma_requisicao(url), range(total)))
    duracao = time.perf_counter() - inicio

    ok = [r for r in resultados if r[0]]
    falhas = total - len(ok)
    if not ok:
        print("Nenhuma requisição deu certo. A URL está certa?")
        sys.exit(1)

    tempos = sorted(r[1] for r in ok)
    cpu = [r[2] for r in ok]
    instancias = Counter(r[3] for r in ok)
    p95 = tempos[int(len(tempos) * 0.95) - 1] if len(tempos) > 1 else tempos[0]

    print()
    print(f"Requisições OK ........ {len(ok)}   falhas: {falhas}")
    print(f"Duração total ......... {duracao:.2f} s")
    print(f"Vazão ................. {len(ok) / duracao:.1f} req/s")
    print(f"Tempo de resposta ..... mediana {statistics.median(tempos):.0f} ms | p95 {p95:.0f} ms | máx {tempos[-1]:.0f} ms")
    print(f"CPU no servidor ....... média {statistics.mean(cpu):.3f} ms por requisição")
    print(f"Instâncias que atenderam: {len(instancias)}")
    for inst, n in instancias.most_common():
        print(f"   {inst}: {n} requisições")
    print()
    print("Repare: o tempo de CPU é uma fração minúscula do tempo total.")
    print("O resto é rede e fila -> a aplicação é limitada por I/O, não por CPU.")


if __name__ == "__main__":
    main()
