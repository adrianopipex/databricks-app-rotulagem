"""Leitura e gravação. No Databricks usa o SQL warehouse; com BANCO_LOCAL, um SQLite."""
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import pandas as pd

ESQUEMA = os.getenv("ESQUEMA", "workspace.rotulagem")
BANCO_LOCAL = os.getenv("BANCO_LOCAL")


def _conectar():
    if BANCO_LOCAL:
        return sqlite3.connect(BANCO_LOCAL)
    from databricks import sql
    from databricks.sdk.core import Config

    # No Databricks Apps, Config() encontra sozinho a identidade do app: não há senha no código.
    cfg = Config()
    return sql.connect(
        server_hostname=cfg.host.replace("https://", "").rstrip("/"),
        http_path=f"/sql/1.0/warehouses/{os.environ['DATABRICKS_WAREHOUSE_ID']}",
        credentials_provider=lambda: cfg.authenticate,
    )


def _tabela(nome):
    return nome if BANCO_LOCAL else f"{ESQUEMA}.{nome}"


def _consultar(comando):
    with closing(_conectar()) as conexao, closing(conexao.cursor()) as cursor:
        cursor.execute(comando)
        colunas = [c[0] for c in cursor.description]
        return pd.DataFrame([tuple(linha) for linha in cursor.fetchall()], columns=colunas)


def ler_mensagens():
    return _consultar(
        f"SELECT id_mensagem, canal, texto FROM {_tabela('mensagens')} ORDER BY id_mensagem"
    )


def ler_rotulos():
    dados = _consultar(
        f"SELECT id_mensagem, pessoa, categoria, tipo, criado_em FROM {_tabela('rotulos')}"
    )
    # O SQLite devolve texto ISO; o warehouse já devolve data e hora
    formato = "ISO8601" if BANCO_LOCAL else None
    dados["criado_em"] = pd.to_datetime(dados["criado_em"], utc=True, format=formato)
    return dados


def gravar(id_mensagem, pessoa, categoria, tipo="rotulo"):
    """Só acrescenta linhas: mudar de opinião gera outra linha e o histórico fica guardado."""
    agora = datetime.now(timezone.utc)
    valores = {
        "id": int(id_mensagem),
        "pessoa": pessoa,
        "categoria": categoria,
        "tipo": tipo,
        "quando": agora.isoformat() if BANCO_LOCAL else agora,
    }
    with closing(_conectar()) as conexao, closing(conexao.cursor()) as cursor:
        cursor.execute(
            f"INSERT INTO {_tabela('rotulos')} (id_mensagem, pessoa, categoria, tipo, criado_em) "
            "VALUES (:id, :pessoa, :categoria, :tipo, :quando)",
            valores,
        )
        if BANCO_LOCAL:
            conexao.commit()
