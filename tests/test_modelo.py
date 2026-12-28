import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).parent.parent
sys.path[:0] = [str(RAIZ / "app"), str(RAIZ / "data"), str(RAIZ / "databricks")]

import gerar_mensagens
import modelo
import regras

AVALIACAO = pd.read_csv(RAIZ / "data/avaliacao.csv")


def mensagens_rotuladas(quantidade):
    mensagens, _, gabarito = gerar_mensagens.gerar()
    dados = pd.DataFrame(mensagens[:quantidade])
    dados["categoria"] = dados["id_mensagem"].map(gabarito)
    return dados


def test_avaliacao_separada_e_equilibrada():
    assert not set(AVALIACAO["texto"]) & set(mensagens_rotuladas(200)["texto"])
    assert AVALIACAO["categoria"].value_counts().to_dict() == {c: 6 for c in regras.CATEGORIAS}


@pytest.mark.parametrize("quantidade, acertos", [(40, 12), (100, 14), (200, 15)])
def test_numeros_do_readme(quantidade, acertos):
    treino = mensagens_rotuladas(quantidade)
    medidas, _ = modelo.avaliar(modelo.treinar(treino), treino, AVALIACAO)
    assert medidas["acerto"] == pytest.approx(acertos / 24)
    assert medidas["acerto_chute"] == pytest.approx(6 / 24)


def test_classifica_o_que_falta():
    todas = mensagens_rotuladas(200)
    previsoes = modelo.classificar(modelo.treinar(todas.head(40)), todas.iloc[40:])
    assert len(previsoes) == 160
    assert previsoes["confianca"].between(0, 1).all()


def test_uma_categoria_so_avisa():
    so_elogio = mensagens_rotuladas(200).query("categoria == 'Elogio'")
    with pytest.raises(ValueError, match="duas categorias"):
        modelo.treinar(so_elogio)
