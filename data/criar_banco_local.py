"""Cria um SQLite com os mesmos dados, para testar o app no computador."""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent


def criar(destino):
    Path(destino).unlink(missing_ok=True)
    conexao = sqlite3.connect(destino)
    pd.read_csv(PASTA / "mensagens.csv").to_sql("mensagens", conexao, index=False)
    ana = pd.read_csv(PASTA / "rotulos_ana.csv")
    ana["tipo"] = "rotulo"
    ana["criado_em"] = "2026-01-01T00:00:00+00:00"
    ana.to_sql("rotulos", conexao, index=False)
    conexao.commit()
    conexao.close()


if __name__ == "__main__":
    criar(sys.argv[1] if len(sys.argv) > 1 else "local.db")
