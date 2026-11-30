#!/usr/bin/env bash
# Script de apresentação (Linux / macOS / Git Bash).
# Não faz build nem deploy: só acorda a aplicação na nuvem e abre os links.
# Uso:  bash apresentacao/apresentar.sh

PASTA="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(dirname "$PASTA")"

APP_URL=$(grep '^APP_URL=' "$PASTA/links.txt" | cut -d= -f2- | tr -d '\r' | sed 's:/*$::')
GITHUB_URL=$(grep '^GITHUB_URL=' "$PASTA/links.txt" | cut -d= -f2- | tr -d '\r' | sed 's:/*$::')

abrir() {
  echo "  abrindo $1"
  if command -v xdg-open >/dev/null; then xdg-open "$1" >/dev/null 2>&1 &
  elif command -v open >/dev/null; then open "$1"
  else start "" "$1"; fi
}

acordar() {
  echo; echo "Acordando a aplicação em $APP_URL ..."
  for i in $(seq 1 24); do
    if curl -fsS --max-time 15 "$APP_URL/health" >/dev/null 2>&1; then
      echo "  no ar!"
      curl -s --max-time 15 "$APP_URL/api/info"; echo
      return
    fi
    echo "  tentativa $i ainda sem resposta, esperando..."
    sleep 5
  done
  echo "  A aplicação não respondeu. Confira o painel do Render."
}

acordar

while true; do
  echo
  echo "=== Analisador de Texto - Apresentação ARQ II ==="
  echo " 1) Abrir a aplicação na nuvem"
  echo " 2) Abrir o repositório no GitHub"
  echo " 3) Abrir o Dockerfile (GitHub)"
  echo " 4) Abrir o Mapa de Arquitetura (GitHub)"
  echo " 5) Abrir o /api/info (JSON da máquina na nuvem)"
  echo " 6) Rodar teste de carga: 100 usuários simultâneos"
  echo " 7) Abrir tudo (1 a 4)"
  echo " 8) Acordar a aplicação de novo"
  echo " 9) Abrir os SLIDES no PowerPoint"
  [ -f "$RAIZ/roteiro/README.md" ] && echo "10) Abrir o roteiro de falas (só existe no PC do grupo)"
  echo " 0) Sair"
  read -rp "Escolha: " op
  case "$op" in
    1) abrir "$APP_URL" ;;
    2) abrir "$GITHUB_URL" ;;
    3) abrir "$GITHUB_URL/blob/main/Dockerfile" ;;
    4) abrir "$GITHUB_URL/blob/main/docs/ARQUITETURA.md" ;;
    5) abrir "$APP_URL/api/info" ;;
    6) python3 "$RAIZ/ferramentas/teste_carga.py" "$APP_URL" 100 3 || python "$RAIZ/ferramentas/teste_carga.py" "$APP_URL" 100 3 ;;
    7) abrir "$APP_URL"; abrir "$GITHUB_URL"; abrir "$GITHUB_URL/blob/main/Dockerfile"; abrir "$GITHUB_URL/blob/main/docs/ARQUITETURA.md" ;;
    8) acordar ;;
    9) if [ -f "$RAIZ/roteiro/Apresentacao_AEDN2_Analisador_Nuvem.pptx" ]; then abrir "$RAIZ/roteiro/Apresentacao_AEDN2_Analisador_Nuvem.pptx"; else echo "  slides não encontrados neste PC"; fi ;;
    10) if [ -f "$RAIZ/roteiro/README.md" ]; then abrir "$RAIZ/roteiro/README.md"; else echo "  roteiro não encontrado neste PC"; fi ;;
    0) exit 0 ;;
    *) echo "  opção inválida" ;;
  esac
done
