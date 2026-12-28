# Databricks notebook source
# MAGIC %md
# MAGIC # 3. Treinar o modelo com os rótulos do app
# MAGIC Lê os rótulos gravados pelo app, treina um classificador de texto, mede o acerto em mensagens novas e classifica o que ninguém rotulou.

# COMMAND ----------

# MAGIC %pip install -q scikit-learn==1.9.1

# COMMAND ----------

import sys

import pandas as pd

sys.path.append("../app")
import modelo
import regras

ESQUEMA = "workspace.rotulagem"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Conjunto de treino
# MAGIC As mesmas regras do app: só consenso entre pessoas ou decisão da revisão.

# COMMAND ----------

mensagens = spark.table(f"{ESQUEMA}.mensagens").toPandas()
rotulos = spark.table(f"{ESQUEMA}.rotulos").toPandas()
treino = regras.conjunto_treino(regras.consolidar(mensagens, rotulos))
print(f"{len(treino)} exemplos prontos para treino")
display(treino.groupby("categoria").size().reset_index(name="exemplos"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Treinar e avaliar
# MAGIC As mensagens de `avaliacao.csv` foram escritas à parte e nunca entram no treino.

# COMMAND ----------

classificador = modelo.treinar(treino)
medidas, detalhe = modelo.avaliar(classificador, treino, pd.read_csv("../data/avaliacao.csv"))
print(f"Acerto do modelo: {medidas['acerto']:.0%}")
print(f"Acerto de quem sempre chuta a categoria mais comum: {medidas['acerto_chute']:.0%}")
display(detalhe)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Classificar o que ninguém rotulou
# MAGIC Grava em `previsoes`. As de menor confiança são as melhores candidatas para rotular em seguida.

# COMMAND ----------

rotuladas = set(rotulos["id_mensagem"])
restantes = mensagens[~mensagens["id_mensagem"].isin(rotuladas)]
if restantes.empty:
    print("Todas as mensagens já têm rótulo")
else:
    previsoes = modelo.classificar(classificador, restantes).sort_values("confianca")
    (
        spark.createDataFrame(previsoes)
        .write.mode("overwrite")
        .saveAsTable(f"{ESQUEMA}.previsoes")
    )
    display(previsoes)
