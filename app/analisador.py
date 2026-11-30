"""
Lógica do analisador de texto.

Tudo aqui é Python puro (só biblioteca padrão). A função principal é
`analisar(texto)`, que recebe uma string e devolve um dicionário com as
estatísticas. Ela não sabe nada de HTTP: isso fica no servidor.py.
Separar assim facilita testar e explicar.
"""

import re
import time
from collections import Counter

# Palavras muito comuns que não dizem nada sobre o assunto do texto.
# Ficam de fora do "top palavras" pra ranking não virar "de, a, o, que...".
STOPWORDS = {
    "a", "à", "às", "ao", "aos", "as", "o", "os", "um", "uma", "uns", "umas",
    "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "por",
    "pelo", "pela", "pelos", "pelas", "para", "pra", "com", "sem", "sob",
    "e", "ou", "mas", "que", "se", "como", "quando", "onde", "porque",
    "é", "ser", "foi", "são", "era", "está", "estão", "ter", "tem", "têm",
    "eu", "tu", "ele", "ela", "nós", "vós", "eles", "elas", "você", "vocês",
    "me", "te", "lhe", "nos", "vos", "lhes", "seu", "sua", "seus", "suas",
    "meu", "minha", "meus", "minhas", "isso", "isto", "aquilo", "esse",
    "essa", "este", "esta", "aquele", "aquela", "não", "sim", "já", "mais",
    "muito", "muita", "também", "só", "bem", "então", "há", "num", "numa",
    "the", "of", "and", "to", "in", "is", "it",
}

# Listas bem simples pra um "sentimento básico". Não é IA nem NLP de verdade:
# só contamos quantas palavras positivas e negativas aparecem.
POSITIVAS = {
    "bom", "boa", "bons", "boas", "ótimo", "ótima", "excelente", "feliz",
    "alegre", "alegria", "amor", "amei", "adorei", "gostei", "legal",
    "incrível", "maravilhoso", "maravilhosa", "sucesso", "perfeito",
    "perfeita", "rápido", "rápida", "fácil", "eficiente", "melhor",
    "positivo", "positiva", "lindo", "linda", "top", "show", "satisfeito",
    "satisfeita", "funciona", "funcionou", "aprovado", "aprovada", "vitória",
    "obrigado", "obrigada", "parabéns", "recomendo", "esperança",
}
NEGATIVAS = {
    "ruim", "ruins", "péssimo", "péssima", "horrível", "triste", "tristeza",
    "ódio", "odiei", "detestei", "chato", "chata", "fracasso", "erro",
    "erros", "problema", "problemas", "lento", "lenta", "difícil", "pior",
    "negativo", "negativa", "feio", "feia", "falha", "falhou", "quebrado",
    "quebrada", "travou", "bug", "insatisfeito", "insatisfeita", "reprovado",
    "reprovada", "derrota", "medo", "raiva", "caro", "cara", "atrasado",
}

# Uma "palavra" é uma sequência de letras (com acento), podendo ter hífen ou
# apóstrofo no meio: "guarda-chuva", "d'água". Números ficam de fora.
RE_PALAVRA = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*")
# Fim de frase: ponto, exclamação, interrogação ou reticências.
RE_FIM_FRASE = re.compile(r"[.!?…]+")
# Parágrafo: blocos separados por pelo menos uma linha em branco.
RE_PARAGRAFO = re.compile(r"\n\s*\n")

PALAVRAS_POR_MINUTO = 200  # velocidade média de leitura de um adulto


def _sentimento(palavras):
    pos = sum(1 for p in palavras if p in POSITIVAS)
    neg = sum(1 for p in palavras if p in NEGATIVAS)
    total = pos + neg
    # Pontuação entre -1 (só negativas) e +1 (só positivas).
    pontuacao = 0.0 if total == 0 else (pos - neg) / total
    if pontuacao > 0.2:
        rotulo = "positivo"
    elif pontuacao < -0.2:
        rotulo = "negativo"
    else:
        rotulo = "neutro"
    return {
        "rotulo": rotulo,
        "pontuacao": round(pontuacao, 2),
        "positivas": pos,
        "negativas": neg,
    }


def analisar(texto, top=10):
    """Analisa o texto e devolve um dicionário com as estatísticas."""
    inicio = time.perf_counter_ns()

    palavras = [p.lower() for p in RE_PALAVRA.findall(texto)]
    frases = [f for f in RE_FIM_FRASE.split(texto) if f.strip()]
    paragrafos = [p for p in RE_PARAGRAFO.split(texto.strip()) if p.strip()]

    contagem = Counter(p for p in palavras if p not in STOPWORDS and len(p) > 1)
    total_palavras = len(palavras)
    minutos = total_palavras / PALAVRAS_POR_MINUTO

    resultado = {
        "caracteres": len(texto),
        "caracteres_sem_espaco": sum(1 for c in texto if not c.isspace()),
        "palavras": total_palavras,
        "palavras_unicas": len(set(palavras)),
        "frases": len(frases),
        "paragrafos": len(paragrafos),
        "media_letras_por_palavra": (
            round(sum(len(p) for p in palavras) / total_palavras, 2)
            if total_palavras else 0
        ),
        "media_palavras_por_frase": (
            round(total_palavras / len(frases), 2) if frases else 0
        ),
        "palavra_mais_longa": max(palavras, key=len) if palavras else "",
        "tempo_leitura_segundos": round(minutos * 60),
        "top_palavras": [
            {"palavra": p, "vezes": n} for p, n in contagem.most_common(top)
        ],
        "sentimento": _sentimento(palavras),
    }

    # Quanto tempo de CPU a análise levou. Normalmente é bem menos de 1 ms,
    # o que mostra na prática que a aplicação é limitada por I/O (rede),
    # e não por processamento.
    resultado["tempo_processamento_ms"] = round(
        (time.perf_counter_ns() - inicio) / 1_000_000, 3
    )
    return resultado
