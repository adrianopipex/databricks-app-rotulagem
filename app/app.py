from pathlib import Path

import altair as alt
import streamlit as st

import banco
import regras

LOGO = str(Path(__file__).parent / "logo.svg")
COMO_USAR = """
**1. Rotular.** Leia a mensagem e escolha o que o cliente quer. Na dúvida, clique em *Pular por enquanto*.

| Categoria | Escolha quando o cliente... |
|---|---|
| Reclamação | relata um problema ou está insatisfeito, mesmo com ironia |
| Dúvida | pede uma informação, inclusive sobre trocas e devoluções |
| Elogio | termina satisfeito, mesmo citando um detalhe ruim |
| Cancelamento | já decidiu cancelar ou pede estorno |

**2. Conferir a qualidade.** Cada mensagem precisa da opinião de duas pessoas. Quando elas discordam, alguém revisa e decide a categoria final.

**3. Baixar o conjunto de treino.** Só entram mensagens com consenso ou já revisadas.
"""

st.set_page_config(page_title="Rotula", page_icon=LOGO, layout="wide")


def pessoa_logada():
    # O Databricks Apps faz o login e repassa o e-mail neste cabeçalho.
    email = st.context.headers.get("X-Forwarded-Email")
    if email:
        return email.split("@")[0]
    if banco.BANCO_LOCAL:
        return "teste.local"
    st.error("Não foi possível identificar quem está usando o app.")
    st.stop()


@st.cache_data(ttl=600, show_spinner="Carregando mensagens...")
def mensagens_em_cache():
    return banco.ler_mensagens()


@st.cache_data(ttl=30, show_spinner="Carregando rótulos...")
def rotulos_em_cache():
    return banco.ler_rotulos()


def salvar(id_mensagem, categoria, tipo="rotulo"):
    try:
        banco.gravar(id_mensagem, pessoa, categoria, tipo)
    except Exception as erro:
        print(f"Falha ao gravar: {erro!r}")
        st.session_state["erro"] = "Não foi possível gravar. Veja os logs do app."
        return
    rotulos_em_cache.clear()
    st.toast(f"Gravado: {categoria}")


def pular(id_mensagem):
    pulados = st.session_state.setdefault("pulados", [])
    if id_mensagem in pulados:
        pulados.remove(id_mensagem)
    pulados.append(id_mensagem)


pessoa = pessoa_logada()
mensagens = mensagens_em_cache()
rotulos = rotulos_em_cache()
consolidado = regras.consolidar(mensagens, rotulos)
treino = regras.conjunto_treino(consolidado)

coluna_logo, coluna_titulo = st.columns([1, 9], vertical_alignment="center")
coluna_logo.image(LOGO, width=88)
coluna_titulo.title("Rotula", anchor=False)
coluna_titulo.caption(
    f"Rotulagem de mensagens para ciência de dados · você está rotulando como **{pessoa}**"
)
if "erro" in st.session_state:
    st.error(st.session_state.pop("erro"))

# Abre sozinho para quem ainda não rotulou nada
with st.expander("Como usar", expanded=pessoa not in set(rotulos["pessoa"])):
    st.markdown(COMO_USAR)

aba_rotular, aba_qualidade, aba_treino = st.tabs(
    ["Rotular", "Qualidade dos rótulos", "Conjunto de treino"]
)

with aba_rotular:
    fila = regras.fila(mensagens, rotulos, pessoa, st.session_state.get("pulados", []))
    feitas = len(mensagens) - len(fila)
    st.progress(feitas / max(len(mensagens), 1), text=f"{feitas} de {len(mensagens)} mensagens")
    if fila.empty:
        st.success("Fila concluída. Não há mensagens esperando por você.")
    else:
        atual = fila.iloc[0]
        numero = int(atual["id_mensagem"])
        with st.container(border=True):
            st.caption(f"Mensagem {numero} · {atual['canal']}")
            st.subheader(atual["texto"], anchor=False)
        st.write("Qual é a intenção do cliente?")
        colunas = st.columns(len(regras.CATEGORIAS))
        for coluna, categoria in zip(colunas, regras.CATEGORIAS):
            coluna.button(
                categoria,
                key=f"rotulo_{numero}_{categoria}",
                on_click=salvar,
                args=(numero, categoria),
                width="stretch",
            )
        st.button("Pular por enquanto", on_click=pular, args=(numero,))

with aba_qualidade:
    contagem = consolidado["situacao"].value_counts().reindex(regras.STATUS, fill_value=0)
    outras = sorted(set(rotulos["pessoa"]) - {pessoa})
    outra = st.selectbox("Comparar meus rótulos com", outras) if outras else None
    medida = regras.concordancia(rotulos, pessoa, outra)
    c1, c2, c3 = st.columns(3)
    c1.metric("Mensagens em comum", medida["total"])
    c2.metric("Concordância", "–" if medida["simples"] is None else f"{medida['simples']:.0%}")
    c3.metric(
        "Kappa de Cohen",
        "–" if medida["kappa"] is None else f"{medida['kappa']:.2f}".replace(".", ","),
        help="Concordância descontando o que aconteceria por acaso. 1 é concordância total.",
    )

    st.subheader("Situação das mensagens", anchor=False)
    dados = contagem.rename_axis("Situação").reset_index(name="Mensagens")
    barras = alt.Chart(dados).encode(
        y=alt.Y("Situação", sort=regras.STATUS, title=None, axis=alt.Axis(labelLimit=220)),
        x=alt.X("Mensagens", title=None, axis=None),
    )
    st.altair_chart(
        barras.mark_bar(color="#E5B54A", cornerRadiusEnd=4)
        + barras.mark_text(align="left", dx=6, color="#FFFFFF").encode(text="Mensagens"),
        width="stretch",
    )

    divergentes = consolidado[consolidado["situacao"] == regras.DIVERGENCIA]
    st.subheader(f"Divergências para revisar: {len(divergentes)}", anchor=False)
    if divergentes.empty:
        st.info("Nenhuma divergência aberta.")
    else:
        textos = divergentes.set_index("id_mensagem")["texto"]
        escolhida = st.selectbox(
            "Mensagem", list(textos.index), format_func=lambda i: f"{i} · {textos[i]}"
        )
        votos = regras.opinioes(rotulos)
        votos = votos[votos["id_mensagem"] == escolhida][["pessoa", "categoria"]]
        st.dataframe(votos, hide_index=True, width="stretch")
        final = st.radio(
            "Categoria final", regras.CATEGORIAS, index=None, horizontal=True, key=f"final_{escolhida}"
        )
        st.button(
            "Gravar decisão",
            on_click=salvar,
            args=(escolhida, final, "decisao"),
            disabled=final is None,
        )

with aba_treino:
    st.write("Entram aqui as mensagens com consenso entre pessoas ou decididas na revisão.")
    st.metric("Exemplos prontos para treino", len(treino))
    if not treino.empty:
        st.dataframe(treino, hide_index=True, width="stretch")
        st.download_button(
            "Baixar CSV", treino.to_csv(index=False).encode("utf-8-sig"), "treino.csv", "text/csv"
        )
