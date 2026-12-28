# Databricks notebook source
# MAGIC %md
# MAGIC # 2. Dar as permissões ao app
# MAGIC O app tem identidade própria (service principal). Copie o valor de `DATABRICKS_CLIENT_ID` na aba **Environment** do app, cole no campo acima e execute.

# COMMAND ----------

import uuid

dbutils.widgets.text("id_do_app", "")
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
