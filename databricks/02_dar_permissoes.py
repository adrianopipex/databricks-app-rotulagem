# Databricks notebook source
# MAGIC %md
# MAGIC # 2. Dar as permissões ao app
# MAGIC O app tem identidade própria (service principal). 
# MAGIC
# MAGIC 1. Execute só a próxima célula. Ela cria o campo `id_do_app`.
# MAGIC 2. Na página inicial do app, copie o **App ID**.
# MAGIC 3. Neste notebook, abra o painel **Parameters** na lateral esquerda, cole o valor em `id_do_app` e clique em **Run all**.

# COMMAND ----------

dbutils.widgets.text("id_do_app", "")

# COMMAND ----------

import uuid

# Validar como UUID impede que outro texto entre no comando SQL
id_do_app = str(uuid.UUID(dbutils.widgets.get("id_do_app").strip()))

# COMMAND ----------

# Leitura no schema e escrita somente na tabela de rótulos
for comando in [
    f"GRANT USE CATALOG ON CATALOG workspace TO `{id_do_app}`",
    f"GRANT USE SCHEMA, SELECT ON SCHEMA workspace.rotulagem TO `{id_do_app}`",
    f"GRANT MODIFY ON TABLE workspace.rotulagem.rotulos TO `{id_do_app}`",
]:
    spark.sql(comando)

display(spark.sql("SHOW GRANTS ON SCHEMA workspace.rotulagem"))
