"""Treino e avaliação do classificador. Usado pelo notebook 03 e também no computador:

    python databricks/modelo.py treino.csv
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline


def treinar(treino):
    if treino["categoria"].nunique() < 2:
        raise ValueError("Rotule mensagens de pelo menos duas categorias antes de treinar.")
    modelo = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode"),
        LogisticRegression(class_weight="balanced", max_iter=1000),
    )
    return modelo.fit(treino["texto"], treino["categoria"])


def avaliar(modelo, treino, avaliacao):
    """Acerto em mensagens que não passaram pelo treino, comparado com chutar a mais comum."""
    referencia = DummyClassifier(strategy="most_frequent").fit(treino["texto"], treino["categoria"])
    detalhe = classificar(modelo, avaliacao)
    return {
        "exemplos_treino": len(treino),
        "mensagens_avaliadas": len(avaliacao),
        "acerto": accuracy_score(avaliacao["categoria"], detalhe["previsao"]),
        "acerto_chute": accuracy_score(
            avaliacao["categoria"], referencia.predict(avaliacao["texto"])
        ),
    }, detalhe


def classificar(modelo, mensagens):
    probabilidades = modelo.predict_proba(mensagens["texto"])
    resultado = mensagens.copy()
    resultado["previsao"] = modelo.classes_[probabilidades.argmax(axis=1)]
    resultado["confianca"] = probabilidades.max(axis=1).round(3)
    return resultado


if __name__ == "__main__":
    treino = pd.read_csv(sys.argv[1])
    avaliacao = pd.read_csv(Path(__file__).parent.parent / "data" / "avaliacao.csv")
    medidas, detalhe = avaliar(treinar(treino), treino, avaliacao)
    print(medidas)
    print(detalhe.to_string(index=False))
