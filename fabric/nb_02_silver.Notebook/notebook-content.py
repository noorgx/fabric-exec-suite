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

# Silver: typed, latest batch per key, rules -> quarantine tables (silver_quarantine_*).
from contoso_lake import silver

result = silver.build(spark, 'Tables/bronze_', 'Tables/silver_')
bad = {t: r['quarantined'] for t, r in result.items() if r['quarantined']}
if sum(bad.values()) > 0.01 * sum(r['rows'] for r in result.values()):
    raise RuntimeError(f'more than 1% of rows quarantined: {bad}')
mssparkutils.notebook.exit(str(result))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

