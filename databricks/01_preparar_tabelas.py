# Databricks notebook source
# MAGIC %md
# MAGIC # 1. Preparar as tabelas
# MAGIC Cria o schema e as tabelas usadas pelo app. Pode ser executado de novo: os rótulos já gravados são mantidos.

# COMMAND ----------

import pandas as pd

ESQUEMA = "workspace.rotulagem"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA}")

# COMMAND ----------

mensagens = pd.read_csv("../data/mensagens.csv")
(
    spark.createDataFrame(mensagens, "id_mensagem BIGINT, canal STRING, texto STRING")
    .write.mode("overwrite")
    .saveAsTable(f"{ESQUEMA}.mensagens")
)

# COMMAND ----------

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {ESQUEMA}.rotulos (
  id_mensagem BIGINT NOT NULL,
  pessoa STRING NOT NULL,
  categoria STRING NOT NULL,
  tipo STRING NOT NULL COMMENT 'rotulo ou decisao',
  criado_em TIMESTAMP NOT NULL
)
""")

# Rótulos da avaliadora fictícia, só na primeira execução
if spark.table(f"{ESQUEMA}.rotulos").isEmpty():
    ana = pd.read_csv("../data/rotulos_ana.csv")
    spark.createDataFrame(ana, "id_mensagem BIGINT, pessoa STRING, categoria STRING") \
        .createOrReplaceTempView("rotulos_ana")
    spark.sql(f"""
    INSERT INTO {ESQUEMA}.rotulos
    SELECT id_mensagem, pessoa, categoria, 'rotulo', current_timestamp() FROM rotulos_ana
    """)

# COMMAND ----------

total_mensagens = spark.table(f"{ESQUEMA}.mensagens").count()
total_ana = spark.table(f"{ESQUEMA}.rotulos").where("pessoa = 'ana.ficticia'").count()
assert total_mensagens == 200, total_mensagens
assert total_ana == 40, total_ana
print(f"Tudo certo: {total_mensagens} mensagens e {total_ana} rótulos iniciais")
