"""Tiny helper: run SQL on the FE workspace SQL warehouse and print / return results as markdown.

    python scripts/dbsql.py "SELECT 1"
"""
import os
import sys
import time

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = os.environ.get("NPM_PROFILE", "febar-ws")
WAREHOUSE = os.environ.get("NPM_WAREHOUSE", "9645c6ac789e91bf")
CATALOG = os.environ.get("NPM_CATALOG", "cedip_febar_catalog")

_w = None


def client(profile=PROFILE):
    global _w
    if _w is None:
        _w = WorkspaceClient(profile=profile)
    return _w


def query(sql, w=None, catalog=CATALOG, warehouse=WAREHOUSE):
    w = w or client()
    r = w.statement_execution.execute_statement(statement=sql, warehouse_id=warehouse, catalog=catalog,
                                                wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(2)
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"{r.status.state}: {r.status.error.message if r.status.error else ''}\n{sql}")
    cols = [c.name for c in r.manifest.schema.columns] if r.manifest and r.manifest.schema.columns else []
    rows = (r.result.data_array or []) if r.result else []
    chunk = r.result.next_chunk_index if r.result else None
    while chunk:
        nxt = w.statement_execution.get_statement_result_chunk_n(r.statement_id, chunk)
        rows += nxt.data_array or []
        chunk = nxt.next_chunk_index
    return cols, rows


def to_md(cols, rows, max_rows=50):
    if not cols:
        return "_(no result set)_"
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows[:max_rows]:
        out.append("| " + " | ".join("" if v is None else str(v).replace("|", "\\|").replace("\n", " ") for v in r) + " |")
    if len(rows) > max_rows:
        out.append(f"\n_{len(rows) - max_rows} more rows not shown_")
    return "\n".join(out)


if __name__ == "__main__":
    print(to_md(*query(sys.argv[1]), max_rows=int(os.environ.get("MAX_ROWS", 60))))
