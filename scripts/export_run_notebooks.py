"""Export every notebook task of a Databricks job run, with its real cell outputs, as .ipynb + readable .md.

    python scripts/export_run_notebooks.py <job_run_id> [--out notebooks_executed/<label>]

The job-run export API returns an HTML page with the executed notebook embedded (base64 + URL-encoded JSON).
We decode it and write (1) a Jupyter notebook with outputs and (2) a Markdown rendering, so the run evidence is
plain text in the repo.
"""
import argparse
import base64
import json
import re
import urllib.parse
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import ViewsToExport


def decode_model(html: str) -> dict:
    m = re.search(r"__DATABRICKS_NOTEBOOK_MODEL = '([^']+)'", html)
    return json.loads(urllib.parse.unquote(base64.b64decode(m.group(1)).decode()))


def md_table(cols, rows, max_rows=40):
    def cell(v):
        s = "" if v is None else str(v)
        s = s.replace("|", "\\|").replace("\n", " ")
        return s if len(s) < 220 else s[:217] + "..."
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows[:max_rows]]
    if len(rows) > max_rows:
        out.append(f"\n_{len(rows) - max_rows} more rows_")
    return "\n".join(out)


def outputs_of(cmd):
    res = cmd.get("results") or {}
    items = res.get("data") if res.get("type") == "listResults" else ([res] if res.get("type") else [])
    outs = []
    for it in items or []:
        t = it.get("type")
        if t in ("ansi", "text"):
            outs.append(("text", it.get("data") or ""))
        elif t == "table":
            cols = [c.get("name") for c in (it.get("schema") or [])]
            outs.append(("table", (cols, it.get("data") or [])))
        elif t == "mimeBundle":
            d = it.get("data") or {}
            txt = d.get("text/plain")
            if txt and txt not in ("DataFrame[]",) and not txt.startswith("DataFrame["):
                outs.append(("text", txt if isinstance(txt, str) else "".join(txt)))
        elif t == "html":
            outs.append(("text", re.sub(r"<[^>]+>", " ", it.get("data") or "")[:2000]))
    if res.get("type") == "error" or cmd.get("errorSummary"):
        outs.append(("error", (cmd.get("errorSummary") or "") + "\n" + str(cmd.get("error") or "")[:3000]))
    return outs


def to_ipynb_and_md(nb: dict, title: str):
    cells, md = [], [f"# Executed notebook: {title}\n"]
    for cmd in sorted(nb["commands"], key=lambda c: c.get("position", 0)):
        src = cmd.get("command", "")
        if src.startswith("%md"):
            body = src[3:].lstrip("\n")
            cells.append({"cell_type": "markdown", "metadata": {}, "source": body})
            md.append(body + "\n")
            continue
        outs, ip_outs = outputs_of(cmd), []
        md.append("```python\n" + src.rstrip() + "\n```\n")
        for kind, val in outs:
            if kind == "table":
                cols, rows = val
                table = md_table(cols, rows)
                ip_outs.append({"output_type": "display_data", "metadata": {},
                                "data": {"text/markdown": table, "text/plain": table}})
                md.append("**Output:**\n\n" + table + "\n")
            elif kind == "error":
                ip_outs.append({"output_type": "stream", "name": "stderr", "text": val})
                md.append("**Error:**\n```\n" + val + "\n```\n")
            elif val.strip():
                ip_outs.append({"output_type": "stream", "name": "stdout", "text": val})
                md.append("**Output:**\n```\n" + val.rstrip()[:6000] + "\n```\n")
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "source": src, "outputs": ip_outs})
    ipynb = {"nbformat": 4, "nbformat_minor": 5, "cells": cells,
             "metadata": {"language_info": {"name": "python"}, "databricks_notebook": title}}
    return ipynb, "\n".join(md)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id", type=int)
    ap.add_argument("--out", default=None)
    ap.add_argument("--profile", default="febar-ws")
    a = ap.parse_args()
    w = WorkspaceClient(profile=a.profile)
    run = w.jobs.get_run(a.run_id)
    out = Path(a.out or f"notebooks_executed/run_{a.run_id}")
    out.mkdir(parents=True, exist_ok=True)
    tasks = run.tasks or []
    if not tasks:  # one-time submit run with a single task returns itself
        tasks = [run]
    # a repaired run lists every attempt of a task: keep the latest one, note the earlier failures
    latest, earlier = {}, {}
    for t in sorted(tasks, key=lambda t: (t.attempt_number or 0, t.start_time or 0)):
        if t.task_key in latest:
            prev = latest[t.task_key]
            earlier.setdefault(t.task_key, []).append(prev.state.result_state.value if prev.state and prev.state.result_state else "?")
        latest[t.task_key] = t
    tasks = sorted(latest.values(), key=lambda t: t.start_time or 0)
    index = [f"# Job run {a.run_id}: {run.run_name}\n", f"Run page: {run.run_page_url}\n",
             "| task | state | notebook (with outputs) |", "|---|---|---|"]
    for t in tasks:
        state = t.state.result_state.value if t.state and t.state.result_state else str(t.state.life_cycle_state if t.state else "")
        if t.task_key in earlier:
            state += f" (repaired; earlier attempt {', '.join(earlier[t.task_key])})"
        if not t.notebook_task:
            index.append(f"| {t.task_key} | {state} | (not a notebook task) |")
            continue
        try:
            exp = w.jobs.export_run(t.run_id, views_to_export=ViewsToExport.CODE)
        except Exception as e:  # e.g. task EXCLUDED by a condition: nothing was executed
            index.append(f"| {t.task_key} | {state} | not executed ({type(e).__name__}) |")
            print(f"skipped {t.task_key} ({state})")
            continue
        name = Path(t.notebook_task.notebook_path).name
        nb = decode_model(exp.views[0].content)
        ipynb, md = to_ipynb_and_md(nb, f"{name} (task {t.task_key}, run {t.run_id})")
        (out / f"{t.task_key}__{name}.ipynb").write_text(json.dumps(ipynb, indent=1))
        (out / f"{t.task_key}__{name}.md").write_text(md)
        index.append(f"| {t.task_key} | {state} | [{name}.md]({t.task_key}__{name}.md) |")
        print(f"exported {t.task_key} ({state})")
    (out / "README.md").write_text("\n".join(index) + "\n")


if __name__ == "__main__":
    main()
