"""Grant the app's service principal read access to the Lakebase synced tables (schema `lakebase`).

The app resource creates the SP's Postgres role and lets it own its `app` schema. Synced tables are owned by
the deployer, so the SP needs USAGE + SELECT (including future snapshot re-creations).

    python scripts/grant_lakebase_app_access.py --app npm-command-center
"""
import argparse

import psycopg
from databricks.sdk import WorkspaceClient

ap = argparse.ArgumentParser()
ap.add_argument("--app", default="npm-command-center")
ap.add_argument("--branch", default="projects/npm-funnel/branches/production")
ap.add_argument("--profile", default="febar-ws")
a = ap.parse_args()

w = WorkspaceClient(profile=a.profile)
sp = w.apps.get(a.app).service_principal_client_id
ep = next(iter(w.postgres.list_endpoints(parent=a.branch)))
tok = w.postgres.generate_database_credential(endpoint=ep.name).token
with psycopg.connect(host=ep.status.hosts.host, dbname="databricks_postgres", user=w.current_user.me().user_name,
                     password=tok, sslmode="require", autocommit=True) as con:
    for stmt in [f'GRANT USAGE ON SCHEMA lakebase TO "{sp}"',
                 f'GRANT SELECT ON ALL TABLES IN SCHEMA lakebase TO "{sp}"',
                 f'ALTER DEFAULT PRIVILEGES IN SCHEMA lakebase GRANT SELECT ON TABLES TO "{sp}"',
                 'CREATE SCHEMA IF NOT EXISTS app',
                 f'GRANT USAGE, CREATE ON SCHEMA app TO "{sp}"',
                 f'GRANT ALL ON ALL TABLES IN SCHEMA app TO "{sp}"',
                 f'ALTER DEFAULT PRIVILEGES IN SCHEMA app GRANT ALL ON TABLES TO "{sp}"',
                 'ALTER TABLE IF EXISTS app.seller_actions REPLICA IDENTITY FULL']:  # required by Lakebase CDF -> Delta
        con.execute(stmt)
        print("ok:", stmt)
    rows = con.execute("""SELECT table_schema, table_name, privilege_type FROM information_schema.role_table_grants
                          WHERE grantee = %s ORDER BY 1, 2""", (sp,)).fetchall()
    for r in rows:
        print(r)
