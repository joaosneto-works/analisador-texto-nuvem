# Mapa de Arquitetura — Analisador de Texto

**Grupo:** João Silvestre Neto e Guilherme Fernandes
**Disciplina:** Arquitetura de Computadores II (CMP1059) — Prof. Dr. Rovilson Mezencio

## Componentes e como eles conversam

```mermaid
flowchart LR
    U["Usuário<br/>(navegador ou curl)"] -- "HTTPS" --> E["Borda do Render<br/>TLS + proxy reverso<br/>(acorda o container)"]
    E -- "HTTP :PORT" --> C

    subgraph C["Container Docker (python:3.12-alpine)<br/>Render Free: 512 MB RAM / ~0,15 vCPU"]
        S["servidor.py<br/>ThreadingHTTPServer<br/>1 thread por conexão"] --> A["analisador.py<br/>regex + Counter<br/>(CPU < 1 ms)"]
        S --> H["static/index.html<br/>página web"]
    end

    G["GitHub<br/>código + Dockerfile"] -- "push na main" --> B["Render Build<br/>docker build"] -- "imagem" --> C
```

| Peça | Onde roda | O que faz |
|---|---|---|
| `static/index.html` | No navegador do usuário | Tela com a caixa de texto. Chama a API com `fetch` e desenha os resultados. |
| `servidor.py` | Dentro do container, no Render | Servidor HTTP (biblioteca padrão do Python). Entrega a página e as rotas `/api/analisar`, `/api/info` e `/health`. |
| `analisador.py` | Dentro do container, no Render | Faz a conta de verdade: palavras, frases, parágrafos, top palavras e sentimento. |
| Borda do Render | Infraestrutura do Render | Cuida do HTTPS, recebe a requisição e repassa para o container. Se o container estiver dormindo, ela o acorda. |
| GitHub + Render Build | Nuvem | A cada `git push`, o Render baixa o código, roda o `docker build` com o nosso Dockerfile e troca o container. |

O caminho de uma requisição: navegador → HTTPS → Render → container → `servidor.py` → `analisador.py` → JSON de volta pelo mesmo caminho.

## Por que cada escolha

| Escolha | O que escolhemos | Por quê |
|---|---|---|
| **Provedor** | Render.com (plano Free) | Aceita Dockerfile direto do GitHub, dá HTTPS de graça e não pede cartão de crédito. O AWS, o Google Cloud e o Azure pedem cartão no cadastro. O ponto fraco é que a app dorme depois de 15 min sem uso; o script de apresentação acorda ela antes. |
| **Máquina** | ~0,15 vCPU e 512 MB de RAM (plano Free) | É o que o plano grátis dá, e sobra. O `/api/info` lê os limites direto do cgroup: 0,15 vCPU de uma máquina de 8 CPUs e 512 MB. Cada análise gasta menos de 1 ms de CPU e o processo usa ~19 MB de RAM. Pagar por mais CPU não mudaria quase nada, porque o gargalo é a rede. |
| **Linguagem** | Python 3.12, só biblioteca padrão | O texto se resolve com regex e `Counter`, que o Python já tem. Sem Flask e sem dependências externas, não tem `pip install` no build e o código fica fácil de explicar. |
| **Imagem / tamanho** | `python:3.12-alpine` (~50 MB) | Alpine é uma distro mínima. A `python:3.12` completa passa de 1 GB e a `slim` fica perto de 130 MB. Imagem menor sobe mais rápido (importante no cold start) e tem menos coisa para dar problema de segurança. |
| **Usuário do container** | `appuser` (não root) | Se alguém achar uma falha no código, não ganha root dentro do container. |

## Ligação com a teoria do semestre

**CPU ou I/O? (caps. 14 e 16)**
A aplicação é **limitada por I/O**. O próprio sistema mede isso: o campo `tempo_processamento_ms` mostra que a análise usa ~0,4 ms de CPU, enquanto a requisição inteira pela internet leva de 100 a 300 ms. Mais de 99% do tempo é rede. Por isso usamos threads: enquanto uma conexão espera a rede, a CPU atende outra. E por isso uma máquina pequena basta.

**Memória**
O processo Python ocupa ~19 MB de RSS, e o `/api/info` mostra o valor real lido do `/proc/self/status`.

Um detalhe que dá para mostrar ao vivo: o campo **Kernel** no `/api/info` aparece como `Linux ...-aws`. Esse é o kernel da máquina da AWS onde o Render roda, e não um kernel do container. É a prova de que o container compartilha o kernel do host, ao contrário de uma VM. Limitamos o texto a 100 KB por requisição. Assim nenhum usuário consegue estourar os 512 MB do container mandando um arquivo gigante.

**Docker ou máquina virtual? (Seminários Nuvem)**
Uma VM emula o hardware inteiro e carrega um sistema operacional completo, com kernel próprio. O container compartilha o kernel do host e leva só a aplicação e as bibliotecas dela. Na prática, o nosso container tem ~50 MB e sobe em menos de 1 segundo; uma VM teria GBs e levaria minutos. O mesmo Dockerfile roda igual no nosso PC, no PC do professor e no Render ("funciona na minha máquina" deixa de ser desculpa).

**ARM ou x86? (cap. 13, RISC)**
A `python:3.12-alpine` é multi-arquitetura: o mesmo Dockerfile gera imagem para x86_64 e para arm64, sem trocar uma linha. O Render roda a nossa app em x86_64 (dá para ver em `/api/info`, no campo `arquitetura`). Se fôssemos para a AWS, uma instância **Graviton (ARM)** seria a escolha natural. O ARM é RISC: instruções simples e de tamanho fixo, decodificação mais barata e menos transistores gastos em lógica de controle. Isso dá mais desempenho por watt e por dólar, e a AWS cobra ~20% a menos pelo Graviton. Como o nosso código é Python puro, sem nada compilado para uma arquitetura específica, a migração seria trivial.

**E com 100 usuários simultâneos? (caps. 17 e 18)**
Testamos com `ferramentas/teste_carga.py`. Rodando local, 100 usuários simultâneos deram 0 falhas, ~1000 req/s e mediana de 68 ms. Na nuvem, com 0,15 vCPU, também deu 0 falhas, mas a mediana subiu de 227 ms (1 usuário) para ~1,1 s (100 usuários): as requisições fazem fila esperando a CPU. Os números completos estão no README. O caminho para crescer:
1. **Escala vertical**: mais vCPU na mesma instância. As threads aproveitam melhor enquanto esperam I/O.
2. **Escala horizontal**: várias cópias do container atrás do balanceador de carga do Render. A app não guarda estado (*stateless*), então qualquer instância atende qualquer pedido. O `/api/info` mostra o ID da instância, e dá para ver pedidos caindo em instâncias diferentes. É o mesmo raciocínio dos multiprocessadores e multicore: dividir trabalho independente entre várias unidades.
3. Se a CPU um dia virasse gargalo (textos enormes), o GIL do Python limitaria as threads a um núcleo. Aí a saída seria vários processos (multiprocessing) ou várias instâncias.

**Quanto custa por mês? (Seminários Nuvem)**
- **Render Free:** R$ 0 (750 horas de instância por mês, mais que o mês inteiro).
- **Sem dormir (Render Starter):** US$ 7/mês, cerca de R$ 40.
- **Para comparar:** no Google Cloud Run, o nível gratuito cobre 2 milhões de requisições por mês, então o custo também seria zero para o nosso uso.
