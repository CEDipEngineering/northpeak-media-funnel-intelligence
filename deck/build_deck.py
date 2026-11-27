"""Build the business deck (HTML -> PDF + Markdown) from live numbers in the lakehouse.

    python deck/build_deck.py          # writes deck/NorthPeak_Media_Funnel_Intelligence.{html,pdf,md}
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from dbsql import query  # noqa: E402

OUT = Path(__file__).parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def one(sql):
    cols, rows = query(sql)
    return dict(zip(cols, [None if v is None else float(v) if _isnum(v) else v for v in rows[0]]))


def _isnum(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def many(sql):
    cols, rows = query(sql)
    return [dict(zip(cols, r)) for r in rows]


def m(v, d=1):
    v = float(v)
    return f"${v / 1e9:.2f}B" if abs(v) >= 1e9 else f"${v / 1e6:.{d}f}M"


def p(v, d=1):
    return f"{float(v) * 100:.{d}f}%"


def numbers():
    n = {}
    n["fy"] = many("""SELECT fiscal_year, sum(committed_amount) c, sum(delivered_spend) d, sum(forecast_delivered) f,
                             sum(leakage_forecast) l, sum(revenue_at_risk_open) r
                      FROM gold.jbp_commit_forecast GROUP BY 1 ORDER BY 1""")
    for r in n["fy"]:
        r["real"] = float(r["d"]) / float(r["c"])
        r["freal"] = float(r["f"]) / float(r["c"])
    n["k"] = one("""SELECT count_if(status='Open') open_c, count_if(status='Open' AND risk_tier='High') high_c,
                           sum(CASE WHEN status='Open' THEN planned_budget END) open_budget,
                           sum(revenue_at_risk) rar,
                           sum(CASE WHEN status='Open' AND risk_tier='High' THEN revenue_at_risk END) rar_high,
                           count(DISTINCT CASE WHEN status='Open' THEN seller_id END) sellers
                    FROM gold.campaign_360""")
    n["c3"] = many("""SELECT measurement_path, MEASURE(stage_conversion_rate) conv, MEASURE(median_days_in_stage) days,
                             MEASURE(budget_lost_in_stage) lost
                      FROM gold.mv_campaign_funnel WHERE stage = 'C3 - Proposal & Measurement' AND fiscal_year IN ('FY26','FY27')
                      GROUP BY 1 ORDER BY 2""")
    n["lost_by_stage"] = many("""SELECT stage, MEASURE(budget_lost_in_stage) lost FROM gold.mv_campaign_funnel
                                 WHERE fiscal_year = 'FY26' GROUP BY 1 ORDER BY 1""")
    n["clean_share"] = many("""SELECT fiscal_year, avg(CASE WHEN measurement_path = 'Clean Room Closed-Loop' THEN 1.0 ELSE 0 END) s
                               FROM gold.fct_campaign GROUP BY 1 ORDER BY 1""")
    n["notes"] = one("""WITH ai AS (SELECT DISTINCT campaign_id FROM gold.note_insights WHERE blocker_category <> 'None')
                        SELECT count_if(c.status='Open' AND a.campaign_id IS NOT NULL) open_with_ai_blocker,
                               count_if(c.status='Open' AND a.campaign_id IS NOT NULL AND c.seller_tagged_blocker IS NULL) untagged
                        FROM gold.fct_campaign c LEFT JOIN ai a USING (campaign_id)""")
    n["green_lost"] = one("""SELECT avg(CASE WHEN c.seller_health = 'Green' THEN 1.0 ELSE 0 END) green_share
                             FROM gold.campaign_360 c WHERE c.status = 'Open' AND c.risk_tier = 'High'""")
    bt = many("SELECT * FROM ml.backtest_results")[0]
    n["bt"] = {k: float(v) if _isnum(v) else v for k, v in bt.items()}
    n["auc"] = one("""SELECT 1 x""")
    return n


def build(n, model_metrics):
    fy = {r["fiscal_year"]: r for r in n["fy"]}
    f25, f26, f27 = fy["FY25"], fy["FY26"], fy["FY27"]
    k, bt = n["k"], n["bt"]
    recover = bt["annualized_recoverable_usd_at_25pct_save"]
    lift_pts = recover / float(f27["c"])
    std = next(r for r in n["c3"] if r["measurement_path"] == "Standard Reporting")
    cr = next(r for r in n["c3"] if r["measurement_path"] == "Clean Room Closed-Loop")
    clean = {r["fiscal_year"]: float(r["s"]) for r in n["clean_share"]}
    seller_hours = 120 * 3 * 48
    slides = []

    def slide(title, body, kicker=""):
        slides.append((title, body, kicker))

    slide("Turning committed ad dollars into delivered revenue",
          f"""<div class="hero">NorthPeak Media+ · Funnel Command Center</div>
          <p class="lead">An AI-ranked, governed view of every Joint Business Plan commitment and the campaigns that must deliver it,
          from Salesforce raw data to a seller's next action.</p>
          <div class="kpis"><div><b>{m(recover)}</b><span>recoverable media revenue / year</span></div>
          <div><b>+{lift_pts * 100:.1f} pts</b><span>commit realization</span></div>
          <div><b>{bt['median_lead_time_days']:.0f} days</b><span>early warning before a campaign is lost</span></div></div>
          <p class="small">Prepared for: SVP &amp; GM, NorthPeak Media+ (executive sponsor) · VP Ad Sales &amp; Revenue Operations (domain owner)</p>""",
          "NorthPeak Retail · Retail Media")

    slide("The outcome: recover ≈{0} a year of high-margin media revenue".format(m(recover, 0)),
          f"""<table class="t"><tr><th>KPI (buyer's terms)</th><th>Today</th><th>With Funnel Command Center</th></tr>
          <tr><td>Commit realization (delivered ÷ committed)</td><td>{p(f26['real'])} FY26 · {p(f27['freal'])} FY27 forecast</td><td>+{lift_pts * 100:.1f} pts → {p(f27['freal'] + lift_pts)}</td></tr>
          <tr><td>Media revenue recovered</td><td>-</td><td><b>{m(recover)} / yr</b> (≈ {m(recover * 0.75)} contribution at 75% margin)</td></tr>
          <tr><td>Revenue at risk visible <i>today</i></td><td>Found at quarter end</td><td>{m(k['rar'])} across {int(k['open_c']):,} open campaigns, ranked</td></tr>
          <tr><td>Early warning on lost campaigns</td><td>None</td><td>{p(bt['lost_budget_flagged_pct'], 0)} of lost $ flagged, median {bt['median_lead_time_days']:.0f} days ahead</td></tr>
          <tr><td>Seller time on pipeline prep</td><td>~3 h / week</td><td>~{seller_hours:,} hours / yr returned to selling (120 sellers)</td></tr></table>
          <p class="small">Recovery assumes sellers rescue 1 in 4 flagged campaigns (conservative). Annualized from the model back-test on held-out data ({bt['test_window']}).</p>""",
          "Lead with value")

    slide("The problem: commit leakage is growing as the network scales",
          f"""<div class="cols"><div>
          <ul><li>Brands committed <b>{m(f27['c'])}</b> for FY27 (from {m(f25['c'])} in FY25).</li>
          <li>Realization slid from <b>{p(f25['real'])}</b> (FY25) to <b>{p(f26['real'])}</b> (FY26). FY27 is forecast at <b>{p(f27['freal'])}</b>.</li>
          <li>That leaves <b>{m(f27['l'])}</b> of FY27 commitments forecast not to deliver. Unspent budget returns to brands or moves to Amazon Ads and Walmart Connect.</li>
          <li>Leakage is found in Q4, when it is too late to re-plan flights.</li></ul></div>
          <div><ul><li><b>Proposal &amp; Measurement</b> is where campaigns die: clean-room closed-loop campaigns convert <b>{p(cr['conv'])}</b> vs <b>{p(std['conv'])}</b> for standard reporting, and take {float(cr['days']):.0f} vs {float(std['days']):.0f} days.</li>
          <li>Clean-room demand is rising fast: {p(clean.get('FY25', 0), 0)} → {p(clean.get('FY27', 0), 0)} of campaigns.</li>
          <li><b>{int(n['notes']['untagged']):,}</b> open campaigns have a blocker that appears only in seller notes, never in the CRM blocker field.</li>
          <li>{p(n['green_lost']['green_share'], 0)} of today's high-risk campaigns are still marked <b>Green</b> by their seller.</li></ul></div></div>""",
          "Why now")

    slide("What we built: three experiences on one governed platform",
          """<div class="cards"><div><h3>Commit-to-Spend Cockpit</h3><p>For the SVP &amp; GM: committed vs delivered vs forecast, leakage by category and region,
          funnel conversion by measurement path, JBPs with the most revenue at risk.</p></div>
          <div><h3>Seller Work Queue</h3><p>For 120 Account Directors: open campaigns ranked by revenue at risk, plain-English "why",
          the blocker read from their own notes, the playbook action, an AI-drafted plan and email. One click logs the action.</p></div>
          <div><h3>Ask NorthPeak (Genie)</h3><p>For leaders and RevOps: questions in plain English over the same governed KPIs.
          Sellers only ever see their own region.</p></div></div>""",
          "The solution")

    slide("How it works: from Salesforce raw data to a seller's next action",
          """<div class="flow">
          <div><b>Salesforce + ad platform</b><span>JBPs, campaigns, stage history, activities, notes, daily delivery</span></div>
          <div><b>Lakeflow</b><span>Auto Loader, AUTO CDC (SCD1/SCD2), data-quality expectations</span></div>
          <div><b>Unity Catalog</b><span>row filters by region, PII masks, tags, lineage, metric views</span></div>
          <div><b>AI</b><span>Claude reads 40k notes into blockers · LightGBM risk model + SHAP drivers</span></div>
          <div><b>Lakebase</b><span>ms serving for the app + transactional write-back of seller actions</span></div>
          <div><b>App + Genie</b><span>cockpit, work queue, natural-language Q&amp;A</span></div></div>
          <p class="small">One Declarative Automation Bundle deploys it all. One Lakeflow job refreshes it daily. Seller actions flow back to the lakehouse to measure which interventions save campaigns.</p>""",
          "Integrated journey")

    slide("Proof: the model sees losses coming",
          f"""<div class="kpis"><div><b>{model_metrics['auc']:.2f}</b><span>ROC AUC on unseen future data (vs {model_metrics['lr_auc']:.2f} baseline)</span></div>
          <div><b>{model_metrics['lift']:.1f}×</b><span>stall rate in the top-risk decile vs average</span></div>
          <div><b>{p(bt['lost_budget_flagged_pct'], 0)}</b><span>of eventually-lost budget flagged in time</span></div>
          <div><b>{bt['median_lead_time_days']:.0f} days</b><span>median warning before loss</span></div></div>
          <ul><li>Trained on {model_metrics['rows']:,} weekly point-in-time snapshots. Features use only what a seller knew at that moment.</li>
          <li>Top drivers (SHAP): funnel stage and time open, clean-room measurement path, category, brand sentiment and blockers read from notes by AI, competing networks, seller activity.</li>
          <li>Every score explains itself ("Clean-room closed-loop measurement not yet agreed", "Notes flag blocker: Measurement / Clean Room").</li></ul>""",
          "Trust the signal")

    slide("Value math (conservative, transparent)",
          f"""<table class="t"><tr><th>Driver</th><th>Assumption</th><th>Annual value</th></tr>
          <tr><td>Lost campaigns flagged early by the model (back-test)</td><td>{m(bt['lost_budget_usd'] * bt['lost_budget_flagged_pct'])} flagged of {m(bt['lost_budget_usd'])} lost in {bt['months_in_window']:.0f} months</td><td>-</td></tr>
          <tr><td>Sellers rescue 1 in 4 flagged campaigns</td><td>25% save rate</td><td><b>{m(recover)}</b> media revenue</td></tr>
          <tr><td>Contribution margin on media revenue</td><td>75%</td><td>{m(recover * 0.75)}</td></tr>
          <tr><td>Seller time returned (pipeline prep)</td><td>120 sellers × 3 h/wk × 48 wks × $95/h</td><td>{m(seller_hours * 95, 1)} capacity</td></tr>
          <tr><td>Forecast confidence for the Street</td><td>commitment forecast refreshed daily</td><td>qualitative</td></tr></table>
          <p class="small">Every number is reproducible from the lakehouse (gold.jbp_commit_forecast, ml.backtest_results). At a 15% save rate the case is still {m(recover * 0.6)} / yr.</p>""",
          "Quantified impact")

    slide("Built to be trusted by sales, finance and security",
          """<ul><li><b>Least privilege by default:</b> sellers see only their region (Unity Catalog row filters), and the same policy applies in Genie and SQL.</li>
          <li><b>Brand data protected:</b> contact email and phone masked for everyone outside leadership and data engineering. Tagged as PII.</li>
          <li><b>Human in the loop:</b> AI drafts plans and emails from governed facts. The seller edits and sends. Every action is logged.</li>
          <li><b>One source of truth:</b> commit realization and funnel conversion are defined once (metric views) and reused everywhere.</li>
          <li><b>Auditable:</b> lineage from Salesforce extract to app table. Model versions and back-tests tracked in MLflow and Unity Catalog.</li></ul>""",
          "Governance")

    slide("90-day plan",
          """<table class="t"><tr><th>Weeks</th><th>Milestone</th><th>Success measure</th></tr>
          <tr><td>0–2</td><td>Switch landing to Lakeflow Connect for Salesforce. Daily refresh in production</td><td>Data freshness &lt; 24 h</td></tr>
          <tr><td>2–6</td><td>Pilot with the East region (38 sellers) vs control regions</td><td>Stage conversion and realization uplift vs control</td></tr>
          <tr><td>6–10</td><td>Deal Desk and Insights playbooks tied to blockers. Clean-room starter template</td><td>C3 cycle time for clean-room campaigns down 20%</td></tr>
          <tr><td>10–13</td><td>Roll out to all regions. Executive commit forecast in QBRs</td><td>Forecast error ±5% at quarter end</td></tr></table>
          <p><b>Decision today:</b> approve the East-region pilot and name a RevOps owner for the playbooks.</p>""",
          "Next steps")

    css = """
    @page { size: 13.333in 7.5in; margin: 0 }
    body { margin:0; font-family: -apple-system, 'Segoe UI', Inter, Helvetica, Arial, sans-serif; color:#1B3139 }
    .s { width:13.333in; height:7.5in; box-sizing:border-box; padding:0.55in 0.7in; page-break-after:always; position:relative; background:#F9F7F4 }
    .s:first-child { background:#0B2026; color:#fff }
    .kicker { color:#FF3621; font-weight:700; text-transform:uppercase; letter-spacing:.08em; font-size:13px }
    h1 { font-size:34px; margin:6px 0 18px }
    .hero { font-size:22px; color:#FF5F46; font-weight:700; margin-top:40px }
    .lead { font-size:22px; max-width:10in; line-height:1.4 }
    ul { font-size:18px; line-height:1.5 } li { margin:6px 0 }
    .small { font-size:13px; color:#5A6F77 } .s:first-child .small { color:#C9D3D6 }
    .kpis { display:flex; gap:18px; margin:24px 0 } .kpis div { flex:1; background:#fff; border-left:6px solid #FF3621; padding:16px; border-radius:8px; color:#1B3139 }
    .kpis b { font-size:34px; display:block } .kpis span { font-size:14px; color:#5A6F77 }
    .t { border-collapse:collapse; width:100%; font-size:16px; background:#fff } .t th { background:#1B3139; color:#fff; text-align:left; padding:10px }
    .t td { border-bottom:1px solid #DCE0E2; padding:10px; vertical-align:top }
    .cols { display:flex; gap:30px } .cols > div { flex:1 }
    .cards { display:flex; gap:18px } .cards div { flex:1; background:#fff; border-top:6px solid #FF3621; border-radius:8px; padding:18px; font-size:16px; line-height:1.45 }
    .cards h3 { margin-top:0 }
    .flow { display:flex; gap:10px; margin-top:30px } .flow div { flex:1; background:#fff; border-radius:8px; padding:14px; border-top:6px solid #2272B4; position:relative }
    .flow b { display:block; font-size:17px; margin-bottom:6px } .flow span { font-size:14px; color:#5A6F77 }
    .foot { position:absolute; bottom:0.3in; right:0.7in; font-size:11px; color:#8A9BA2 }
    """
    html = ["<html><head><meta charset='utf-8'><style>", css, "</style></head><body>"]
    md = ["# NorthPeak Media+: Funnel Command Center (business deck)\n"]
    for i, (t, b, kck) in enumerate(slides, 1):
        html.append(f"<section class='s'><div class='kicker'>{kck}</div><h1>{t}</h1>{b}"
                    f"<div class='foot'>NorthPeak Media+ · Funnel Command Center · {i}/{len(slides)}</div></section>")
        import re
        txt = re.sub(r"\s*\n\s*", " ", b)
        txt = re.sub(r"<li>", "\n- ", txt)
        txt = re.sub(r"<b>", "**", txt).replace("</b>", "** ")
        txt = re.sub(r"<h3>", "\n### ", txt).replace("</h3>", "\n")
        first = [True]
        def row(m):
            cells = re.findall(r"<t[dh]>(.*?)</t[dh]>", m.group(1))
            line = "| " + " | ".join(cells) + " |"
            if first[0]:
                first[0] = False
                return "\n" + line + "\n|" + "---|" * len(cells)
            return "\n" + line
        txt = re.sub(r"<tr>(.*?)</tr>", row, txt)
        txt = re.sub(r"</(p|div|table|ul)>", "\n", txt)
        txt = re.sub(r"<[^>]+>", "", txt)
        txt = re.sub(r"[ \t]+\n", "\n", txt)
        txt = re.sub(r"\n{3,}", "\n\n", txt).replace("&amp;", "&").replace("&lt;", "<")
        md.append(f"## {i}. {t}\n\n_{kck}_\n\n{txt.strip()}\n")
    html.append("</body></html>")
    return "\n".join(html), "\n".join(md)


if __name__ == "__main__":
    import mlflow
    from mlflow import MlflowClient
    mlflow.set_tracking_uri("databricks://febar-ws")
    c = MlflowClient()
    exp = c.get_experiment_by_name("/Users/carlos.dip@databricks.com/npm_campaign_advance_model")
    runs = c.search_runs([exp.experiment_id], order_by=["start_time DESC"], max_results=10)
    gbm = next(r for r in runs if r.info.run_name == "lightgbm")
    lr = next(r for r in runs if r.info.run_name == "logreg_baseline")
    rows = int(query("SELECT count(*) FROM ml.campaign_snapshot_features WHERE label_available")[1][0][0])
    mm = {"auc": gbm.data.metrics["test_roc_auc"], "lr_auc": lr.data.metrics["test_roc_auc"],
          "lift": gbm.data.metrics["test_top_decile_lift"], "rows": rows}
    n = numbers()
    html, md = build(n, mm)
    (OUT / "NorthPeak_Media_Funnel_Intelligence.html").write_text(html)
    (OUT / "NorthPeak_Media_Funnel_Intelligence.md").write_text(md)
    (OUT / "deck_numbers.json").write_text(json.dumps({"numbers": n, "model": mm}, indent=2, default=str))
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT / 'NorthPeak_Media_Funnel_Intelligence.pdf'}",
                    f"file://{OUT / 'NorthPeak_Media_Funnel_Intelligence.html'}"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("deck written to", OUT)
