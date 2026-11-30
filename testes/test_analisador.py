"""
Testes do analisador (só unittest, nada pra instalar).

Rodar a partir da raiz do projeto:
    python -m unittest discover -s testes -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from analisador import analisar  # noqa: E402


class TestAnalisador(unittest.TestCase):
    def test_texto_vazio(self):
        r = analisar("")
        self.assertEqual(r["palavras"], 0)
        self.assertEqual(r["frases"], 0)
        self.assertEqual(r["paragrafos"], 0)
        self.assertEqual(r["top_palavras"], [])
        self.assertEqual(r["sentimento"]["rotulo"], "neutro")

    def test_contagens_basicas(self):
        r = analisar("Olá mundo. Tudo bem?\n\nSegundo parágrafo aqui!")
        self.assertEqual(r["palavras"], 7)
        self.assertEqual(r["frases"], 3)
        self.assertEqual(r["paragrafos"], 2)

    def test_acentos_e_hifen(self):
        r = analisar("O guarda-chuva da avó está na sala de estar.")
        self.assertEqual(r["palavras"], 9)
        self.assertEqual(r["palavra_mais_longa"], "guarda-chuva")

    def test_numeros_nao_sao_palavras(self):
        self.assertEqual(analisar("Comprei 3 maçãs e 12 peras")["palavras"], 4)

    def test_top_palavras_ignora_stopwords(self):
        r = analisar("O Docker e o Docker e o container. Docker!")
        self.assertEqual(r["top_palavras"][0], {"palavra": "docker", "vezes": 3})
        palavras = [p["palavra"] for p in r["top_palavras"]]
        self.assertNotIn("o", palavras)
        self.assertNotIn("e", palavras)

    def test_sentimento(self):
        self.assertEqual(analisar("Que dia ótimo, estou feliz!")["sentimento"]["rotulo"], "positivo")
        self.assertEqual(analisar("Foi horrível, tudo travou.")["sentimento"]["rotulo"], "negativo")
        self.assertEqual(analisar("A mesa é de madeira.")["sentimento"]["rotulo"], "neutro")

    def test_tempo_leitura(self):
        # 400 palavras a 200 palavras/min = 2 minutos = 120 s
        self.assertEqual(analisar("palavra " * 400)["tempo_leitura_segundos"], 120)


if __name__ == "__main__":
    unittest.main()
