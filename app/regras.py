"""Regras da rotulagem, sem Streamlit e sem banco, para poderem ser testadas."""
import pandas as pd

CATEGORIAS = ["Reclamação", "Dúvida", "Elogio", "Cancelamento"]
SEM_ROTULO = "Sem rótulo"
AGUARDANDO = "Falta segunda opinião"
CONSENSO = "Consenso"
DIVERGENCIA = "Divergência"
DECIDIDA = "Decidida na revisão"
STATUS = [CONSENSO, DECIDIDA, DIVERGENCIA, AGUARDANDO, SEM_ROTULO]


def opinioes(rotulos: pd.DataFrame) -> pd.DataFrame:
    """Última opinião de cada pessoa em cada mensagem (a tabela guarda o histórico)."""
    so_rotulos = rotulos[rotulos["tipo"] == "rotulo"].sort_values("criado_em", kind="stable")
    return so_rotulos.drop_duplicates(["id_mensagem", "pessoa"], keep="last")


def fila(mensagens, rotulos, pessoa, pulados=()):
    """Mensagens que a pessoa ainda não viu; antes, as que já têm uma opinião."""
    atuais = opinioes(rotulos)
    vistas = set(atuais.loc[atuais["pessoa"] == pessoa, "id_mensagem"])
    decididas = set(rotulos.loc[rotulos["tipo"] == "decisao", "id_mensagem"])
    contagem = atuais.groupby("id_mensagem").size()
    pendentes = mensagens[~mensagens["id_mensagem"].isin(vistas | decididas)].copy()
    pendentes["prioridade"] = (pendentes["id_mensagem"].map(contagem).fillna(0) != 1).astype(int)
    pendentes["pulada"] = pendentes["id_mensagem"].isin(set(pulados)).astype(int)
    return pendentes.sort_values(["pulada", "prioridade", "id_mensagem"]).drop(
        columns=["prioridade", "pulada"]
    )


def consolidar(mensagens, rotulos):
    """Situação e categoria final de cada mensagem."""
    atuais = opinioes(rotulos)
    votos = atuais.groupby("id_mensagem")["categoria"].agg(list).to_dict()
    decisoes = (
        rotulos[rotulos["tipo"] == "decisao"]
        .sort_values("criado_em", kind="stable")
        .drop_duplicates("id_mensagem", keep="last")
        .set_index("id_mensagem")["categoria"]
        .to_dict()
    )

    def situacao(id_mensagem):
        if id_mensagem in decisoes:
            return DECIDIDA, decisoes[id_mensagem]
        lista = votos.get(id_mensagem, [])
        if not lista:
            return SEM_ROTULO, None
        if len(lista) == 1:
            return AGUARDANDO, None
        if len(set(lista)) == 1:
            return CONSENSO, lista[0]
        return DIVERGENCIA, None

    resultado = mensagens.copy()
    pares = [situacao(i) for i in resultado["id_mensagem"]]
    resultado["situacao"] = [p[0] for p in pares]
    resultado["categoria"] = [p[1] for p in pares]
    return resultado


def concordancia(rotulos, pessoa_a, pessoa_b):
    """Mensagens em comum, concordância simples e kappa de Cohen (None se indefinido)."""
    atuais = opinioes(rotulos)
    a = atuais[atuais["pessoa"] == pessoa_a].set_index("id_mensagem")["categoria"]
    b = atuais[atuais["pessoa"] == pessoa_b].set_index("id_mensagem")["categoria"]
    comum = a.index.intersection(b.index)
    total = len(comum)
    if total == 0:
        return {"total": 0, "simples": None, "kappa": None}
    a, b = a.loc[comum], b.loc[comum]
    observada = float((a == b).mean())
    acaso = sum(float((a == c).mean()) * float((b == c).mean()) for c in CATEGORIAS)
    kappa = None if acaso >= 1 else (observada - acaso) / (1 - acaso)
    return {"total": total, "simples": observada, "kappa": kappa}


def conjunto_treino(consolidado):
    pronto = consolidado[consolidado["categoria"].notna()]
    return pronto[["id_mensagem", "texto", "categoria"]].reset_index(drop=True)
