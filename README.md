# Analisador de Texto na Nuvem

Trabalho da **AED N2 — Aplicação na Nuvem** de Arquitetura de Computadores II (CMP1059), PUC Goiás, com o Prof. Dr. Rovilson Mezencio.

**Grupo:** João Silvestre Neto e Guilherme Fernandes

- **Aplicação no ar:** https://analisador-texto.onrender.com
- **Repositório:** https://github.com/joaosneto-works/analisador-texto-nuvem
- **Mapa de Arquitetura completo:** [docs/ARQUITETURA.md](docs/ARQUITETURA.md)

> A aplicação está no plano gratuito do Render, que "dorme" depois de 15 minutos sem acesso. Se a primeira abertura demorar uns 30 a 60 segundos, é ela acordando. Depois disso, fica rápida.

---

## Que problema isso resolve

Quem escreve redação, artigo, post ou trabalho de faculdade quase sempre precisa saber quantas palavras tem o texto, quanto tempo leva para ler e se não está repetindo demais a mesma palavra. A ideia foi fazer uma ferramenta simples que faz isso: você cola o texto e recebe na hora:

- número de caracteres, palavras, palavras únicas, frases e parágrafos;
- tempo estimado de leitura (200 palavras por minuto);
- média de letras por palavra e de palavras por frase;
- as 10 palavras mais usadas, sem contar "de", "a", "que" e outras que não dizem nada;
- um sentimento básico (positivo, negativo ou neutro), contando palavras de duas listas.

A página também tem uma seção **"Onde esta aplicação está rodando"**, que mostra a arquitetura da CPU, a memória usada, o ID da instância e outros dados do container. Ela foi pensada para a apresentação: dá para provar ao vivo que a app está na nuvem e ligar isso com a teoria.

![Aplicação rodando](docs/prints/01-aplicacao.jpg)

## Como está organizado

```
.
├── app/
│   ├── servidor.py        # servidor HTTP (só biblioteca padrão do Python)
│   ├── analisador.py      # a lógica de análise do texto
│   └── static/index.html  # a página web
├── testes/
│   └── test_analisador.py # testes com unittest
├── ferramentas/
│   └── teste_carga.py     # simula N usuários ao mesmo tempo
├── docs/
│   ├── ARQUITETURA.md     # Mapa de Arquitetura (1 página)
│   └── prints/            # prints das etapas
├── apresentacao/
│   ├── apresentar.ps1     # menu da apresentação (Windows)
│   ├── apresentar.sh      # menu da apresentação (Linux/macOS)
│   └── links.txt          # URLs usadas pelos scripts
├── apresentar.bat         # atalho: dois cliques e abre o menu
├── Dockerfile
├── .dockerignore
└── render.yaml            # configuração do deploy no Render
```

A gente decidiu **não usar nenhum framework**, nem Flask, nem FastAPI. O Python já vem com `http.server`, `json` e `re`, e isso basta para esse problema. A vantagem é que não tem `requirements.txt` nem `pip install`, a imagem fica pequena e dá para explicar cada linha do código.

### As rotas

| Método | Rota | O que faz |
|---|---|---|
| GET | `/` | Página web |
| POST | `/api/analisar` | Recebe `{"texto": "..."}` e devolve as estatísticas em JSON |
| GET | `/api/info` | Informações da máquina/container (CPU, RAM, instância, uptime) |
| GET | `/health` | Responde `ok`. O Render usa para saber se o container está vivo |

Exemplo usando só o terminal:

```bash
curl -X POST https://analisador-texto.onrender.com/api/analisar \
     -H "Content-Type: application/json" \
     -d '{"texto": "O Docker é ótimo. O Docker é rápido!"}'
```

---

## Pré-requisitos

Depende de como você quer rodar:

| Para... | Precisa de |
|---|---|
| Só usar a aplicação | Um navegador. Abra https://analisador-texto.onrender.com |
| Rodar localmente sem Docker | [Python 3.10 ou mais novo](https://www.python.org/downloads/) (nada mais) |
| Rodar com Docker | [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/Mac) ou Docker Engine (Linux) |
| Publicar na nuvem | Conta no [GitHub](https://github.com) e no [Render](https://render.com) (as duas são grátis e o Render não pede cartão) |

## Rodando localmente (sem Docker)

```bash
git clone https://github.com/joaosneto-works/analisador-texto-nuvem.git
cd analisador-texto-nuvem
python app/servidor.py
```

Abra **http://localhost:8080** no navegador. Para parar, `Ctrl + C`.

Para usar outra porta: `PORT=5000 python app/servidor.py` no Linux/macOS, ou `$env:PORT=5000; python app/servidor.py` no PowerShell.

### Testes

```bash
python -m unittest discover -s testes -v
```

São 7 testes cobrindo texto vazio, acentos, palavras com hífen, números, stopwords, sentimento e tempo de leitura.

## Rodando com Docker

Na pasta do projeto:

```bash
# 1. Monta a imagem a partir do Dockerfile
docker build -t analisador-texto .

# 2. Sobe o container, ligando a porta 8080 do PC na 8080 do container
docker run --rm -p 8080:8080 analisador-texto
```

Abra **http://localhost:8080**. Outros comandos que valem a pena mostrar:

```bash
docker images analisador-texto    # mostra o tamanho da imagem (~50 MB)
docker stats                      # CPU e memória do container em tempo real
```

### O Dockerfile, linha por linha

O arquivo [Dockerfile](Dockerfile) está todo comentado, mas o resumo é este:

| Linha | O que faz e por quê |
|---|---|
| `FROM python:3.12-alpine` | Parte de uma imagem que já tem Python 3.12 sobre o Alpine Linux, uma distro mínima. A imagem final fica com ~50 MB, contra mais de 1 GB da `python:3.12` normal. Ela também é multi-arquitetura (x86 e ARM). |
| `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080` | Não gera `.pyc` (o container é descartável), não segura o log em buffer (assim os logs aparecem na hora no painel da nuvem) e define a porta padrão. |
| `WORKDIR /app` | Cria e entra na pasta `/app` dentro do container. |
| `RUN adduser -D -H appuser` | Cria um usuário sem senha e sem home, para não rodar como root. |
| `COPY --chown=appuser:appuser app/ .` | Copia só o código da pasta `app/` para dentro da imagem, já com o dono certo. O `.dockerignore` deixa de fora testes, docs e `.git`. |
| `USER appuser` | Daqui pra frente tudo roda como esse usuário comum. |
| `EXPOSE 8080` | Documenta a porta que o servidor escuta. Quem publica de fato é o `-p` do `docker run` ou a nuvem. |
| `CMD ["python", "servidor.py"]` | Comando que inicia o container. Na forma de lista, o Python vira o processo principal (PID 1) e recebe direto o sinal `SIGTERM` quando a nuvem desliga o container. O `servidor.py` trata esse sinal e fecha tudo direitinho. |

Repare que não tem `pip install`: como não usamos bibliotecas externas, o build é praticamente só copiar arquivos.

---

## Publicando na nuvem (Render.com)

Escolhemos o Render porque ele faz o build direto do nosso Dockerfile, dá HTTPS de graça e não pede cartão de crédito. A configuração inteira está no [render.yaml](render.yaml).

**Passo a passo para um colega reproduzir:**

1. Faça um fork deste repositório (ou suba o código para um repositório seu no GitHub).
2. Crie uma conta em https://render.com usando **"Sign in with GitHub"**.
3. No painel do Render, clique em **New → Blueprint**.
4. Escolha o repositório. O Render lê o `render.yaml` sozinho e mostra o serviço `analisador-texto` (Docker, plano Free).
5. Clique em **Deploy Blueprint**. Ele vai rodar o `docker build` e subir o container. Isso leva uns 2 a 3 minutos na primeira vez.
6. Quando o status ficar **Live**, a URL aparece no topo da página do serviço (algo como `https://analisador-texto-xxxx.onrender.com`).

Para atualizar depois de um `git push`, é só ir no serviço e clicar em **Manual Deploy → Deploy latest commit**. Se você instalar o app do Render no GitHub (ele oferece isso no cadastro), o deploy passa a ser automático a cada push. No nosso caso conectamos pela URL pública do repositório, então fazemos o deploy manual.

![Deploy no Render](docs/prints/02-render-deploy.jpg)

> Alternativa sem o Blueprint: **New → Web Service**, escolher o repositório, em *Language* escolher **Docker** e o plano **Free**. O resto o Render detecta pelo Dockerfile.

### Conferindo se está no ar

```bash
curl https://analisador-texto.onrender.com/health      # deve responder: ok
curl https://analisador-texto.onrender.com/api/info    # mostra CPU, RAM e instância na nuvem
```

![/api/info na nuvem](docs/prints/03-api-info.jpg)

---

## Mapa de Arquitetura (resumo)

O mapa completo, com o diagrama e a justificativa de cada escolha, está em **[docs/ARQUITETURA.md](docs/ARQUITETURA.md)**. Em poucas linhas:

```
Navegador ──HTTPS──▶ Borda do Render (TLS, proxy) ──▶ Container Docker (python:3.12-alpine)
                                                        └─ servidor.py ──▶ analisador.py
GitHub ──push──▶ Render Build (docker build) ──▶ nova imagem ──▶ container atualizado
```

- **Provedor:** Render Free. Aceita Dockerfile, dá HTTPS e não pede cartão. Custo: R$ 0 por mês.
- **Máquina:** a fatia gratuita do Render: o `/api/info` mostra 0,15 vCPU liberada pelo cgroup (numa máquina física de 8 CPUs) e 512 MB de RAM. Sobra, porque cada análise gasta menos de 1 ms de CPU e o processo usa ~19 MB de RAM.
- **Linguagem:** Python só com biblioteca padrão. Sem dependências, imagem pequena e código fácil de explicar.
- **Container:** Alpine, ~50 MB, usuário sem root.
- **CPU ou I/O:** I/O. A análise leva ~0,4 ms; a ida e volta pela internet, 100 ms ou mais.
- **ARM ou x86:** hoje roda em x86_64. A imagem é multi-arquitetura, então daria para ir para ARM (AWS Graviton, mais barato por desempenho) sem mudar nada.
- **100 usuários:** a app é *stateless*, então dá para escalar na horizontal com várias instâncias atrás do balanceador. O `ferramentas/teste_carga.py` mede isso.

### Teste de carga (100 usuários simultâneos)

```bash
python ferramentas/teste_carga.py https://analisador-texto.onrender.com 100 3
```

| Onde | Requisições | Falhas | Vazão | Mediana | CPU por requisição |
|---|---|---|---|---|---|
| Local (notebook, 12 threads) | 300 | 0 | ~1000 req/s | 68 ms | 0,39 ms |
| Render Free (0,15 vCPU), 100 usuários | 300 | 0 | 79 req/s | 1104 ms | 4,2 ms |
| Render Free (0,15 vCPU), 1 usuário | 10 | 0 | 3,9 req/s | 227 ms | 0,74 ms |

Como ler isso:

- Com **1 usuário**, a resposta leva 227 ms, mas só 0,74 ms disso é processamento. O resto é a ida e volta pela internet até os EUA. Mais de 99% do tempo é I/O.
- Com **100 usuários**, nada falhou, mas a mediana subiu para ~1,1 s. Não é a rede que piorou: é **fila**. Com só 0,15 vCPU, as requisições esperam a vez de usar o processador. O "CPU por requisição" também subiu (de 0,7 para 4,2 ms) porque medimos o tempo de relógio, e o cgroup pausa o processo quando ele estoura a cota de CPU.
- Para atender 100 usuários com folga, o próximo passo seria mais vCPU ou mais instâncias atrás do balanceador (ver o Mapa de Arquitetura).

Uma curiosidade que achamos no caminho: na primeira versão, o servidor derrubava ~15% das conexões com 100 usuários. A culpa era da fila de conexões pendentes do `http.server`, que por padrão aceita só 5. Subimos para 128 (`request_queue_size`) e as falhas sumiram.

---

## Script da apresentação

Para não depender de nada instalado no PC da sala (nem de caminhos do nosso computador), deixamos um menu que abre tudo o que vamos mostrar. Ele **não** faz build nem deploy: só acorda a aplicação na nuvem e abre os links no navegador.

**No Windows:** baixe ou clone o repositório e dê **dois cliques em `apresentar.bat`**. Pelo terminal também funciona:

```powershell
.\apresentar.bat
```

**No Linux / macOS / Git Bash:**

```bash
bash apresentacao/apresentar.sh
```

Ao abrir, ele chama o `/health` até a app responder (para ela não estar dormindo na hora da demo) e mostra um menu:

```
 1) Abrir a aplicação na nuvem
 2) Abrir o repositório no GitHub
 3) Abrir o Dockerfile (GitHub)
 4) Abrir o Mapa de Arquitetura (GitHub)
 5) Abrir o /api/info (JSON da máquina na nuvem)
 6) Rodar teste de carga: 100 usuários simultâneos   (só se tiver Python)
 7) Abrir tudo (1 a 4)
 8) Acordar a aplicação de novo
```

Se a URL mudar, é só editar `apresentacao/links.txt`.

**Dica para o dia:** rode o script uns 5 minutos antes de começar, para a app já estar acordada.

## Slides

Os slides e o roteiro da apresentação ficam num repositório privado do grupo. Aqui fica só o que é preciso para entender, rodar e publicar a aplicação.
