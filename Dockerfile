# ---------------------------------------------------------------------------
# Dockerfile do Analisador de Texto
# Imagem final com ~50 MB, sem nenhuma dependência além do próprio Python.
# ---------------------------------------------------------------------------

# 1) Imagem base: Python 3.12 sobre Alpine Linux.
#    - Alpine é uma distro mínima (~8 MB), então a imagem fica bem menor que
#      a python:3.12 "cheia" (~1 GB) ou a slim (~130 MB).
#    - Como a aplicação só usa a biblioteca padrão, não sentimos falta de
#      nada que o Alpine não tem (glibc, compiladores etc.).
#    - Essa imagem é multi-arquitetura: o mesmo Dockerfile gera imagem para
#      x86_64 (amd64) e para ARM (arm64/Graviton) sem mudar nada.
FROM python:3.12-alpine

# 2) Variáveis de ambiente do Python:
#    - PYTHONDONTWRITEBYTECODE=1 -> não gera arquivos .pyc (container é descartável)
#    - PYTHONUNBUFFERED=1        -> print/log sai na hora, sem ficar preso em buffer
#                                   (assim os logs aparecem no painel da nuvem)
#    - PORT=8080                 -> porta padrão; o Cloud Run sobrescreve se quiser
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

# 3) Pasta de trabalho dentro do container. Os próximos comandos rodam a partir dela.
WORKDIR /app

# 4) Cria um usuário comum (sem privilégios de root) para rodar a aplicação.
#    Se alguém explorar uma falha no código, não ganha root no container.
RUN adduser -D -H appuser

# 5) Copia só a pasta app/ (código + página HTML) para dentro da imagem.
#    O .dockerignore garante que testes, README, .git etc. não entram.
#    --chown já deixa os arquivos no nome do usuário criado acima.
COPY --chown=appuser:appuser app/ .

# 6) A partir daqui tudo roda como o usuário sem privilégio.
USER appuser

# 7) Documenta a porta que o servidor escuta (não abre nada sozinho,
#    quem publica a porta é o "docker run -p" ou a nuvem).
EXPOSE 8080

# 8) Comando que inicia o container: sobe o servidor HTTP.
#    Formato em lista (exec form) para o Python ser o processo PID 1 e
#    receber direto o SIGTERM quando a nuvem desligar o container.
CMD ["python", "servidor.py"]
