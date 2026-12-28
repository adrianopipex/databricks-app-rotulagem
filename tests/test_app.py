import importlib
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).parent.parent
sys.path[:0] = [str(RAIZ / "app"), str(RAIZ / "data")]

import criar_banco_local
import gerar_mensagens
import regras


@pytest.fixture
def banco(tmp_path, monkeypatch):
    caminho = tmp_path / "teste.db"
    criar_banco_local.criar(caminho)
    monkeypatch.setenv("BANCO_LOCAL", str(caminho))
    import streamlit

    streamlit.cache_data.clear()  # o cache sobrevive entre testes no mesmo processo
    import banco as modulo

    return importlib.reload(modulo)


def rotular_40(banco):
    _, _, gabarito = gerar_mensagens.gerar()
    for numero in range(1, 41):
        banco.gravar(numero, "bia", gabarito[numero])
    return gabarito


def test_arquivos_iguais_ao_gerador():
    mensagens, ana, _ = gerar_mensagens.gerar()
    pd.testing.assert_frame_equal(pd.read_csv(RAIZ / "data/mensagens.csv"), pd.DataFrame(mensagens))
    pd.testing.assert_frame_equal(pd.read_csv(RAIZ / "data/rotulos_ana.csv"), pd.DataFrame(ana))
    assert len({m["texto"] for m in mensagens}) == 200


def test_fila_prioriza_segunda_opiniao_e_pulo(banco):
    m, r = banco.ler_mensagens(), banco.ler_rotulos()
    assert regras.fila(m, r, "bia").iloc[0]["id_mensagem"] == 1
    assert regras.fila(m, r, "bia", [1]).iloc[0]["id_mensagem"] == 2
    assert regras.fila(m, r, "ana.ficticia").iloc[0]["id_mensagem"] == 41


def test_consenso_divergencia_e_decisao(banco):
    gabarito = rotular_40(banco)
    m = banco.ler_mensagens()
    c = regras.consolidar(m, banco.ler_rotulos())
    assert c["situacao"].value_counts().to_dict() == {
        regras.SEM_ROTULO: 160, regras.CONSENSO: 34, regras.DIVERGENCIA: 6,
    }
    assert len(regras.conjunto_treino(c)) == 34
    numero = c.loc[c["situacao"] == regras.DIVERGENCIA, "id_mensagem"].iloc[0]
    banco.gravar(numero, "bia", gabarito[numero], "decisao")
    c = regras.consolidar(m, banco.ler_rotulos())
    assert len(regras.conjunto_treino(c)) == 35


def test_mudar_de_opiniao_guarda_historico(banco):
    banco.gravar(100, "bia", "Elogio")
    banco.gravar(100, "bia", "Dúvida")
    r = banco.ler_rotulos()
    assert (r["id_mensagem"] == 100).sum() == 2
    atual = regras.opinioes(r)
    assert atual.loc[atual["id_mensagem"] == 100, "categoria"].tolist() == ["Dúvida"]


def test_concordancia(banco):
    assert regras.concordancia(banco.ler_rotulos(), "bia", "ana.ficticia")["total"] == 0
    rotular_40(banco)
    medida = regras.concordancia(banco.ler_rotulos(), "bia", "ana.ficticia")
    assert medida["total"] == 40
    assert medida["simples"] == pytest.approx(0.85)
    assert 0 < medida["kappa"] < medida["simples"]


def test_kappa_calculado_a_mao():
    linhas = []
    pares = [("Elogio", "Elogio")] * 4 + [("Dúvida", "Dúvida")] * 4 + [("Elogio", "Dúvida")] * 2
    for i, (a, b) in enumerate(pares):
        linhas += [(i, "a", a, "rotulo", 1), (i, "b", b, "rotulo", 1)]
    r = pd.DataFrame(linhas, columns=["id_mensagem", "pessoa", "categoria", "tipo", "criado_em"])
    # observada 0,8; acaso 0,6*0,4 + 0,4*0,6 = 0,48
    assert regras.concordancia(r, "a", "b")["kappa"] == pytest.approx(0.32 / 0.52)


def test_tela_grava_ao_clicar(banco):
    from streamlit.testing.v1 import AppTest

    tela = AppTest.from_file(str(RAIZ / "app/app.py"), default_timeout=30).run()
    assert not tela.exception
    tela.button(key="rotulo_1_Dúvida").click().run()
    assert not tela.exception
    r = banco.ler_rotulos()
    assert r.loc[r["pessoa"] == "teste.local", "categoria"].tolist() == ["Dúvida"]
    assert tela.button(key="rotulo_2_Dúvida")


def test_tela_revisa_divergencia(banco):
    from streamlit.testing.v1 import AppTest

    _, ana, gabarito = gerar_mensagens.gerar()
    numero = next(r["id_mensagem"] for r in ana if r["categoria"] != gabarito[r["id_mensagem"]])
    banco.gravar(numero, "teste.local", gabarito[numero])
    tela = AppTest.from_file(str(RAIZ / "app/app.py"), default_timeout=30).run()
    botao = next(b for b in tela.button if b.label == "Gravar decisão")
    assert botao.disabled
    tela.radio[0].set_value(gabarito[numero]).run()
    next(b for b in tela.button if b.label == "Gravar decisão").click().run()
    assert not tela.exception
    r = banco.ler_rotulos()
    assert r.loc[r["tipo"] == "decisao", "id_mensagem"].tolist() == [numero]


def test_pagina_declarada_em_portugues(tmp_path):
    import iniciar

    original = Path(iniciar.streamlit.__file__).parent / "static" / "index.html"
    pagina = tmp_path / "index.html"
    html = re.sub("<html[^>]*>", '<html lang="en">', original.read_text(encoding="utf-8"))
    pagina.write_text(html, encoding="utf-8")
    assert iniciar.declarar_portugues(pagina)
    assert '<html lang="pt-BR" translate="no"' in pagina.read_text(encoding="utf-8")
    assert iniciar.declarar_portugues(pagina)  # repetir não muda nada
