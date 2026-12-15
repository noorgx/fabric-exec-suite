# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "8a3f6d2e-0b51-4b7e-9d0c-6e2f4a1b7c01",
# META       "default_lakehouse_name": "lh_contoso",
# META       "default_lakehouse_workspace_id": "00000000-0000-0000-0000-000000000000"
# META     },
# META     "environment": {
# META       "environmentId": "3c9e1a77-5d24-4f8b-a6e0-2b7d9c4e1f02",
# META       "workspaceId": "00000000-0000-0000-0000-000000000000"
# META     }
# META   }
# META }

# PARAMETERS CELL ********************

landing = "Files/landing/contoso"   # Data Factory copies the day's CSV files here
batch_id = ""

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Bronze: files as delivered + batch metadata (append only). Same code as src/contoso_lake/bronze.py, tested in CI.
import datetime as dt
from contoso_lake import bronze

batch = batch_id or dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%S')
counts = bronze.ingest(spark, landing, 'Tables/bronze_', batch)
mssparkutils.notebook.exit(str(counts))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

