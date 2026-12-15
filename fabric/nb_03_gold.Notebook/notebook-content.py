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

# CELL ********************

# Gold: star schema read by the semantic model through the SQL analytics endpoint (dbo.dim_*, dbo.fact_*).
from contoso_lake import gold

counts = gold.build(spark, 'Tables/silver_', 'Tables/')
for t in counts:
    spark.sql(f'OPTIMIZE {t}')   # V-Order and compaction for Direct Lake / import speed
mssparkutils.notebook.exit(str(counts))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

