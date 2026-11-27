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
    n["notes"] = one("""WITH ai AS (SELECT DISTINCT campaign_id AS ai_campaign_id FROM gold.note_insights WHERE blocker_category <> 'None')
                        SELECT count_if(c.status='Open' AND a.ai_campaign_id IS NOT NULL) open_with_ai_blocker,
                               count_if(c.status='Open' AND a.ai_campaign_id IS NOT NULL AND c.seller_tagged_blocker IS NULL) untagged
                        FROM gold.fct_campaign c LEFT JOIN ai a ON a.ai_campaign_id = c.campaign_id""")
    n["green_lost"] = one("""SELECT avg(CASE WHEN c.seller_health = 'Green' THEN 1.0 ELSE 0 END) green_share
                             FROM gold.campaign_360 c WHERE c.status = 'Open' AND c.risk_tier = 'High'""")
    bt = many("SELECT * FROM ml.backtest_results")[0]
    n["bt"] = {k: float(v) if _isnum(v) else v for k, v in bt.items()}
    n["auc"] = one("""SELECT 1 x""")
    return n


CSS = """
@import url('assets/colors_and_type.css');
@page { size: 1920px 1080px; margin: 0 }
* { box-sizing: border-box }
html, body { margin: 0; background: #0e1a1f }
body { font-family: var(--font-sans); -webkit-print-color-adjust: exact; print-color-adjust: exact }
section.s { width: 1920px; height: 1080px; position: relative; overflow: hidden; background: var(--db-oat-light);
  color: var(--db-ink); padding: 80px 96px 0; page-break-after: always; break-after: page; margin: 0 auto }
section.s.white { background: #fff }
section.s.dark { background: var(--db-ink-deep); color: #F4F1ED }
.kicker { font-size: 16px; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: var(--db-lava) }
.title { font-size: 48px; font-weight: 700; line-height: 1.12; letter-spacing: -.015em; color: var(--db-navy); max-width: 1560px; margin-top: 16px }
.title .em { color: var(--db-lava) }
.rule { height: 3px; background: var(--db-oat-medium); margin: 28px 0 40px; position: relative }
.white .rule { background: #F1EFEA }
.rule::before { content: ""; position: absolute; left: 0; top: 0; height: 3px; width: 96px; background: var(--db-lava) }
.lead { font-size: 24px; line-height: 1.5; color: var(--db-ink-soft); max-width: 1500px }
.foot { position: absolute; left: 96px; right: 96px; bottom: 40px; display: flex; justify-content: space-between; align-items: center;
  font-size: 16px; color: var(--db-ink-muted) }
.foot img { height: 22px }
.dark .foot { color: #7E9098 }
.source { position: absolute; left: 96px; bottom: 88px; font-size: 16px; font-style: italic; color: var(--db-ink-muted); max-width: 1600px; line-height: 1.4 }
.grid { display: grid; gap: 32px }
.card { background: #fff; border-radius: 12px; box-shadow: var(--shadow-md); padding: 40px; display: flex; flex-direction: column; gap: 16px }
.card .pico { width: 64px; height: 64px }
.card h3 { margin: 0; font-size: 32px; font-weight: 700; color: var(--db-navy); letter-spacing: -.01em }
.card .who { font-size: 16px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--db-coral) }
.card p { margin: 0; font-size: 22px; line-height: 1.55; color: var(--db-ink-soft) }
.card .moves { margin-top: auto; padding-top: 24px; border-top: 1px solid var(--db-line) }
.card .moves .ml { font-size: 16px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--db-ink-muted) }
.card .moves .mv { font-size: 48px; font-weight: 700; letter-spacing: -.02em; color: var(--db-navy); margin-top: 8px; line-height: 1 }
.card .moves .md { font-size: 20px; color: var(--db-ink-soft); margin-top: 8px }
.kpi { background: #fff; border-radius: 12px; box-shadow: var(--shadow-sm); border: 1px solid var(--db-line); padding: 32px; display: flex; flex-direction: column; gap: 12px }
.kpi .num { font-size: 56px; font-weight: 700; letter-spacing: -.02em; color: var(--db-navy); line-height: 1 }
.kpi .num.lava { color: var(--db-lava) }
.kpi .lab { font-size: 20px; line-height: 1.4; color: var(--db-ink-soft) }
ul.b { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 20px }
ul.b li { position: relative; padding-left: 32px; font-size: 24px; line-height: 1.45; color: var(--db-ink) }
ul.b li::before { content: ""; position: absolute; left: 0; top: 12px; width: 12px; height: 12px; border-radius: 3px; background: var(--db-coral) }
ul.b li b { color: var(--db-navy) }
.insight { background: var(--db-navy); color: #F4F1ED; border-radius: 12px; padding: 32px 36px; display: flex; flex-direction: column; gap: 12px }
.insight .ih { font-size: 16px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--db-coral) }
.insight .it { font-size: 24px; font-weight: 500; line-height: 1.45 }
.insight .it b { color: #fff }
table.t { border-collapse: separate; border-spacing: 0; width: 100%; border-radius: 12px; overflow: hidden; box-shadow: var(--shadow-sm) }
table.t th { background: var(--db-coral); color: #fff; font-weight: 700; text-align: left; padding: 24px 32px; font-size: 22px }
table.t td { padding: 28px 32px; font-size: 24px; line-height: 1.4; color: var(--db-ink); vertical-align: top; background: #fff }
table.t tr:nth-child(odd) td { background: #F7F6F3 }
table.t td:first-child { font-weight: 700; color: var(--db-navy) }
table.t td.hl { color: var(--db-navy); font-weight: 700 }
table.t .mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums }
/* cover */
.cover { padding: 96px 120px }
.cover .logo { height: 40px }
.cover .eyebrow { margin-top: 136px; font-size: 20px; font-weight: 700; letter-spacing: .2em; text-transform: uppercase; color: var(--db-coral) }
.cover h1 { font-size: 72px; line-height: 1.06; letter-spacing: -.025em; margin: 24px 0 0; color: #fff; max-width: 1100px; font-weight: 700 }
.cover .sub { font-size: 28px; line-height: 1.45; color: #B9C6CB; max-width: 1000px; margin-top: 32px }
.cover .stats { display: flex; gap: 64px; margin-top: 72px; max-width: 1180px }
.cover .stat .n { font-size: 64px; font-weight: 700; letter-spacing: -.03em; color: var(--db-coral); line-height: 1 }
.cover .stat .l { font-size: 20px; color: #B9C6CB; margin-top: 12px; max-width: 320px; line-height: 1.4 }
.cover .nodal { position: absolute; right: -180px; top: 140px; height: 820px; opacity: .85 }
.cover .meta { position: absolute; left: 96px; bottom: 72px; font-size: 18px; color: #7E9098 }
/* flow */
.flow { display: grid; grid-template-columns: repeat(6, 1fr); gap: 0; margin-top: 8px }
.flow .st { background: #fff; border-radius: 12px; box-shadow: var(--shadow-md); padding: 40px 28px; margin-right: 40px; position: relative; min-height: 500px }
.flow .st:last-child { margin-right: 0 }
.flow .st:not(:last-child)::after { content: ""; position: absolute; right: -32px; top: 64px; width: 0; height: 0;
  border-top: 12px solid transparent; border-bottom: 12px solid transparent; border-left: 16px solid var(--db-coral) }
.flow .st img { width: 72px; height: 72px }
.flow .st .n { font-family: var(--font-mono); font-size: 16px; color: var(--db-lava); margin-top: 20px }
.flow .st h4 { margin: 8px 0 16px; font-size: 28px; color: var(--db-navy); line-height: 1.2 }
.flow .st p { margin: 0; font-size: 20px; line-height: 1.55; color: var(--db-ink-soft) }
/* gantt */
.gantt { background: #fff; border-radius: 12px; box-shadow: var(--shadow-sm); border: 1px solid var(--db-line); padding: 32px 40px }
.g-head, .g-row { display: grid; grid-template-columns: 420px 1fr }
.g-cols { display: grid; grid-template-columns: repeat(13, 1fr) }
.g-cols span { font-family: var(--font-mono); font-size: 16px; color: var(--db-ink-muted); padding: 0 0 12px 8px; border-left: 1px solid var(--db-line) }
.g-row { min-height: 96px; align-items: center; border-top: 1px solid var(--db-line) }
.g-row .gl { font-size: 20px; font-weight: 700; color: var(--db-navy); padding-right: 24px; line-height: 1.3 }
.g-row .gl small { display: block; font-size: 16px; font-weight: 400; color: var(--db-ink-soft); margin-top: 4px }
.g-track { position: relative; height: 96px }
.g-bar { position: absolute; top: 50%; transform: translateY(-50%); height: 40px; border-radius: 6px; color: #fff; font-size: 18px;
  font-weight: 700; display: flex; align-items: center; padding: 0 14px; white-space: nowrap }
.g-ms { position: absolute; top: 50%; width: 20px; height: 20px; background: var(--db-lava); transform: translate(-50%, -50%) rotate(45deg); border-radius: 3px }
.g-msl { position: absolute; top: 50%; transform: translate(20px, -50%); font-size: 18px; font-weight: 700; color: var(--db-lava); white-space: nowrap }
.decision { margin-top: 32px; display: flex; gap: 24px; align-items: center; font-size: 24px; color: var(--db-navy) }
.decision .tag { background: var(--db-lava); color: #fff; font-size: 16px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; padding: 10px 16px; border-radius: 6px }
"""


def _bar_chart_realization(rows):
    """Stacked columns: forecast delivered (navy) + leakage (coral) per FY, realization % on top."""
    W, H, base, top = 860, 500, 430, 60
    maxc = max(r[1] for r in rows) * 1.08
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="display:block">']
    for i in range(5):
        v = maxc * i / 4
        y = base - (base - top) * i / 4
        out.append(f'<line x1="80" y1="{y:.1f}" x2="{W - 20}" y2="{y:.1f}" stroke="#E4E2DD"/>'
                   f'<text x="68" y="{y + 5:.1f}" text-anchor="end" font-family="DM Mono" font-size="16" fill="#8A8580">${v / 1e9:.1f}B</text>')
    bw, gap = 150, 110
    for j, (fy, c, delivered, leak, real, is_fc) in enumerate(rows):
        x = 140 + j * (bw + gap)
        hd = (base - top) * delivered / maxc
        hl = (base - top) * leak / maxc
        out.append(f'<rect x="{x}" y="{base - hd:.1f}" width="{bw}" height="{hd:.1f}" fill="#1B3139" rx="4"/>')
        out.append(f'<rect x="{x}" y="{base - hd - hl:.1f}" width="{bw}" height="{hl:.1f}" fill="#FF5F46" rx="4"'
                   + (' fill-opacity="0.85" stroke="#FF5F46" stroke-dasharray="6 4"' if is_fc else '') + '/>')
        out.append(f'<text x="{x + bw / 2}" y="{base - hd - hl - 16:.1f}" text-anchor="middle" font-family="DM Sans" font-size="24" '
                   f'font-weight="700" fill="#1B3139">{real * 100:.1f}%</text>')
        out.append(f'<text x="{x + bw / 2}" y="{base - hd - hl / 2 + 7:.1f}" text-anchor="middle" font-family="DM Sans" font-size="18" '
                   f'font-weight="700" fill="#fff">${leak / 1e6:.0f}M</text>')
        out.append(f'<text x="{x + bw / 2}" y="{base + 32}" text-anchor="middle" font-family="DM Sans" font-size="20" font-weight="700" '
                   f'fill="#1B3139">{fy}{" forecast" if is_fc else ""}</text>')
    out.append('</svg>')
    return "".join(out)


def _baseline_bars(items):
    """Horizontal bars: share of eventually-lost budget flagged, with precision label."""
    W, row = 860, 104
    out = [f'<svg viewBox="0 0 {W} {row * len(items) + 20}" width="100%" style="display:block">']
    for i, (label, share, prec, hl) in enumerate(items):
        y = 10 + i * row
        w = (W - 300) * share / 0.6
        out.append(f'<text x="0" y="{y + 30}" font-family="DM Sans" font-size="20" font-weight="700" fill="#1B3139">{label}</text>'
                   f'<text x="0" y="{y + 58}" font-family="DM Sans" font-size="16" fill="#5A5755">{prec * 100:.0f}% of flags were real losses</text>'
                   f'<rect x="280" y="{y + 16}" width="{W - 300}" height="40" rx="6" fill="#EEEDE9"/>'
                   f'<rect x="280" y="{y + 16}" width="{w:.1f}" height="40" rx="6" fill="{"#FF3621" if hl else "#618794"}"/>'
                   f'<text x="{280 + w + 12:.1f}" y="{y + 44}" font-family="DM Sans" font-size="22" font-weight="700" '
                   f'fill="{"#FF3621" if hl else "#1B3139"}">{share * 100:.0f}%</text>')
    out.append('</svg>')
    return "".join(out)


def _waterfall(steps, total_label):
    """steps: list of (label, value, kind) with kind in start/minus/total."""
    W, H, base, top = 900, 480, 400, 50
    maxv = max(v for _, v, k in steps if k != "minus") * 1.1
    sc = lambda v: (base - top) * v / maxv  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="display:block">',
           f'<line x1="20" y1="{base}" x2="{W - 20}" y2="{base}" stroke="#C9C6BF"/>']
    bw, gap, level = 170, 50, 0
    for i, (label, v, kind) in enumerate(steps):
        x = 40 + i * (bw + gap)
        if kind == "start":
            y0, h, col, level = base - sc(v), sc(v), "#1B3139", v
            txt = f"${v / 1e6:.1f}M"
        elif kind == "minus":
            y0, h, col = base - sc(level), sc(v), "#FF5F46"
            level -= v
            txt = f"−${v / 1e6:.1f}M"
        else:
            y0, h, col = base - sc(v), sc(v), "#FF3621"
            txt = f"${v / 1e6:.1f}M"
        out.append(f'<rect x="{x}" y="{y0:.1f}" width="{bw}" height="{h:.1f}" rx="4" fill="{col}"/>')
        out.append(f'<text x="{x + bw / 2}" y="{y0 - 14:.1f}" text-anchor="middle" font-family="DM Sans" font-size="24" font-weight="700" '
                   f'fill="{col if kind != "start" else "#1B3139"}">{txt}</text>')
        for k, line in enumerate(label.split("|")):
            out.append(f'<text x="{x + bw / 2}" y="{base + 32 + k * 24}" text-anchor="middle" font-family="DM Sans" font-size="18" '
                       f'font-weight="{700 if k == 0 else 400}" fill="{"#1B3139" if k == 0 else "#5A5755"}">{line}</text>')
        if i < len(steps) - 1:
            ny = base - sc(level)
            out.append(f'<line x1="{x + bw}" y1="{ny:.1f}" x2="{x + bw + gap}" y2="{ny:.1f}" stroke="#8A8580" stroke-dasharray="4 4"/>')
    out.append('</svg>')
    return "".join(out)


def _gantt(rows, weeks=13):
    g = ['<div class="gantt"><div class="g-head"><div></div><div class="g-cols">'
         + "".join(f"<span>W{w}</span>" for w in range(weeks)) + "</div></div>"]
    for label, sub, items in rows:
        track = []
        for it in items:
            if it[0] == "bar":
                _, a, b, txt, col = it
                track.append(f'<div class="g-bar" style="left:{a / weeks * 100:.2f}%;width:{(b - a) / weeks * 100:.2f}%;background:{col}">{txt}</div>')
            else:
                _, at, txt = it
                flip = "transform:translate(calc(-100% - 20px),-50%);" if at >= weeks - 2 else ""
                track.append(f'<div class="g-ms" style="left:{at / weeks * 100:.2f}%"></div>'
                             f'<div class="g-msl" style="left:{at / weeks * 100:.2f}%;{flip}">{txt}</div>')
        g.append(f'<div class="g-row"><div class="gl">{label}<small>{sub}</small></div><div class="g-track">{"".join(track)}</div></div>')
    g.append("</div>")
    return "".join(g)


def build(n, model_metrics):
    fy = {r["fiscal_year"]: r for r in n["fy"]}
    f25, f26, f27 = fy["FY25"], fy["FY26"], fy["FY27"]
    k, bt = n["k"], n["bt"]
    recover = bt["net_incremental_revenue_per_year_at_25pct_save_usd"]   # net of replacements and under-delivery
    low = bt["net_incremental_revenue_per_year_at_15pct_save_usd"]
    gross = bt["gross_budget_rescued_per_year_at_25pct_save_usd"]
    rr, dr = bt["replacement_recovery_pct"], bt["saved_campaign_delivery_ratio"]
    lift_pts = recover / float(f27["c"])
    rng = f"{m(low, 0)}–{m(recover, 0)}"
    std = next(r for r in n["c3"] if r["measurement_path"] == "Standard Reporting")
    cr = next(r for r in n["c3"] if r["measurement_path"] == "Clean Room Closed-Loop")
    clean = {r["fiscal_year"]: float(r["s"]) for r in n["clean_share"]}
    seller_hours = int(120 * 1.5 * 48)  # assume the ranked queue halves ~3 h/week of pipeline prep
    untagged = int(n["notes"]["untagged"])
    green = n["green_lost"]["green_share"]
    slides, md = [], []

    def slide(kicker, title, body, md_body, cls="", source=""):
        slides.append((kicker, title, body, cls, source))
        md.append((kicker, title, md_body))

    def foot(i, total, dark=False):
        logo = "databricks-logo-white.svg" if dark else "databricks-logo-full-color.svg"
        return (f'<div class="foot"><span>NorthPeak Media+ · Funnel Command Center</span>'
                f'<span style="display:flex;gap:24px;align-items:center"><span>{i} / {total}</span>'
                f'<img src="assets/brand/{logo}" alt="Databricks"></span></div>')

    # 1 cover -------------------------------------------------------------------------------------------------------
    slides.append(("cover", None, f"""
      <img class="logo" src="assets/brand/databricks-logo-white.svg" alt="Databricks">
      <img class="nodal" src="assets/brand/illustration-nodal-05.svg" alt="">
      <div class="eyebrow">NorthPeak Retail · Retail media</div>
      <h1>Turning committed ad dollars into delivered revenue</h1>
      <div class="sub">An AI-ranked, governed view of every Joint Business Plan and the campaigns that must deliver it, from Salesforce raw data to your sellers' next action.</div>
      <div class="stats">
        <div class="stat"><div class="n">{rng}</div><div class="l">net new media revenue a year</div></div>
        <div class="stat"><div class="n">{bt['median_lead_time_days']:.0f} days</div><div class="l">early warning before a campaign is lost</div></div>
        <div class="stat"><div class="n">{m(k['rar'])}</div><div class="l">revenue at risk today, ranked per seller</div></div>
      </div>
      <div class="meta">Prepared for the SVP &amp; GM, NorthPeak Media+ and the VP Ad Sales &amp; Revenue Operations</div>""", "dark cover", ""))
    md.append(("NorthPeak Retail · Retail media", "Turning committed ad dollars into delivered revenue",
               f"An AI-ranked, governed view of every Joint Business Plan and the campaigns that must deliver it, from Salesforce raw data "
               f"to your sellers' next action.\n\n- **{rng}** net new media revenue a year\n- **{bt['median_lead_time_days']:.0f} days** early "
               f"warning before a campaign is lost\n- **{m(k['rar'])}** revenue at risk today, ranked per seller\n\n"
               "_Prepared for the SVP & GM, NorthPeak Media+ and the VP Ad Sales & Revenue Operations._"))

    # 2 outcome ----------------------------------------------------------------------------------------------------
    rows2 = [("Commit realization (delivered ÷ committed)", f"{p(f26['real'])} FY26 · {p(f27['freal'])} FY27 forecast",
              f"+{lift_pts * 100:.1f} pts → {p(f27['freal'] + lift_pts)} at a 25% save rate"),
             ("Net new media revenue", "-", f"{rng} a year (≈ {m(recover * 0.75)} contribution at 25%, 75% margin)"),
             ("Revenue at risk you can see today", "Found at quarter end", f"{m(k['rar'])} across {int(k['open_c']):,} open campaigns, ranked"),
             ("Early warning on lost campaigns", "None", f"{p(bt['lost_budget_flagged_pct'], 0)} of lost $ flagged, median {bt['median_lead_time_days']:.0f} days ahead"),
             ("Seller time on pipeline prep", "~3 h / week", f"~{seller_hours:,} hours a year back to selling if prep halves")]
    slide("Lead with value", f'You can add <span class="em">{rng}</span> a year of net new, high-margin media revenue',
          '<table class="t"><tr><th style="width:34%">KPI, in your terms</th><th style="width:26%">Today</th><th>With the Funnel Command Center</th></tr>'
          + "".join(f'<tr><td>{a}</td><td>{b}</td><td class="hl">{c}</td></tr>' for a, b, c in rows2) + "</table>",
          "| KPI | Today | With the Funnel Command Center |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows2),
          source=f"Back-test on held-out data ({bt['test_window']}), net of budget that already returns through replacement campaigns "
                 f"({p(rr, 0)}) and normal under-delivery. The save rate is the one assumption; the pilot measures it.")

    # 3 problem ----------------------------------------------------------------------------------------------------
    chart = _bar_chart_realization([
        ("FY25", float(f25["c"]), float(f25["c"]) - float(f25["l"]), float(f25["l"]), float(f25["real"]), False),
        ("FY26", float(f26["c"]), float(f26["c"]) - float(f26["l"]), float(f26["l"]), float(f26["real"]), False),
        ("FY27", float(f27["c"]), float(f27["c"]) - float(f27["l"]), float(f27["l"]), float(f27["freal"]), True)])
    slide("Why now", f'Commit leakage grew to <span class="em">{m(f27["l"], 0)}</span> as the network scaled, and it starts at proposal &amp; measurement',
          f"""<div class="grid" style="grid-template-columns:1.05fr 1fr;align-items:start">
            <div class="card" style="padding:32px 32px 16px"><div style="font-size:20px;font-weight:700;color:var(--db-navy)">Committed JBP dollars: delivered (navy) vs leaked (coral)</div>{chart}</div>
            <div style="display:flex;flex-direction:column;gap:28px">
              <ul class="b">
                <li>Realization slid from <b>{p(f25['real'])}</b> to <b>{p(f26['real'])}</b>; FY27 is forecast at <b>{p(f27['freal'])}</b> on {m(f27['c'])} committed.</li>
                <li>Clean-room campaigns convert <b>{p(cr['conv'])}</b> vs <b>{p(std['conv'])}</b> at proposal &amp; measurement and take <b>{float(cr['days']):.0f} vs {float(std['days']):.0f} days</b>, while their share rose {p(clean.get('FY25', 0), 0)} → {p(clean.get('FY27', 0), 0)}.</li>
                <li><b>{untagged}</b> open campaigns have a blocker that appears only in seller notes, never in the CRM field.</li>
              </ul>
              <div class="insight"><div class="ih">So what</div><div class="it">{p(green, 0)} of today's high-risk campaigns are still marked <b>Green</b>. Your teams find the leak at quarter end, when it is too late to re-plan flights.</div></div>
            </div></div>""",
          f"- Commit realization: {p(f25['real'])} (FY25) → {p(f26['real'])} (FY26) → {p(f27['freal'])} FY27 forecast on {m(f27['c'])} committed; "
          f"{m(f27['l'])} of FY27 commitments forecast not to deliver.\n- Clean-room campaigns convert {p(cr['conv'])} vs {p(std['conv'])} at proposal "
          f"& measurement and take {float(cr['days']):.0f} vs {float(std['days']):.0f} days; their share rose {p(clean.get('FY25', 0), 0)} → "
          f"{p(clean.get('FY27', 0), 0)}.\n- {untagged} open campaigns have a blocker that appears only in seller notes.\n- **So what:** {p(green, 0)} of "
          "today's high-risk campaigns are still marked Green; the leak is found at quarter end.")

    # 4 what we built ----------------------------------------------------------------------------------------------
    cards = [("lakebase-icon-full-color.svg", "SVP & GM", "Commit-to-spend cockpit",
              "Committed vs delivered vs forecast, leakage by category and region, funnel conversion by measurement path, and the JBPs with the most revenue at risk.",
              p(f27['freal']), "FY27 forecast realization, refreshed nightly"),
             ("apps-icon-full-color.svg", "120 Account Directors", "Seller work queue",
              "Open campaigns ranked by revenue at risk, the plain-English why, the blocker read from their own notes, the playbook action and an AI-drafted plan and email. One click logs the action.",
              m(k['rar']), f"at risk across {int(k['open_c']):,} open campaigns, ranked"),
             ("genie-icon-full-color.svg", "Leaders and RevOps", "Ask NorthPeak (Genie)",
              "Questions in plain English over the same governed KPIs. It runs as you, so a seller only ever sees their own region.",
              "One", "definition of every KPI, shared with the cockpit")]
    slide("The solution", "Three experiences on one governed platform, one for each person who moves the number",
          '<div class="grid" style="grid-template-columns:repeat(3,1fr)">' + "".join(
              f'<div class="card" style="min-height:640px"><img class="pico" src="assets/brand/{ic}" alt=""><div class="who">{who}</div><h3>{h}</h3><p>{d}</p>'
              f'<div class="moves"><div class="ml">What it moves</div><div class="mv">{mv}</div><div class="md">{mdsc}</div></div></div>'
              for ic, who, h, d, mv, mdsc in cards) + "</div>",
          "\n".join(f"### {h}\n_{who}_. {d} **{mv}** {mdsc}.\n" for _, who, h, d, mv, mdsc in cards))

    # 5 how it works -----------------------------------------------------------------------------------------------
    flow = [("lakeflow-connect-icon-full-color.svg", "Salesforce + ad platform", "JBPs, campaigns, stage history, activities, notes and daily delivery, landed daily."),
            ("lakeflow-icon-full-color.svg", "Lakeflow", "Auto Loader, AUTO CDC (SCD1 / SCD2) and data-quality expectations, in one job."),
            ("unity-catalog-icon-full-color.svg", "Unity Catalog", "Region row filters, PII masks, governed tags, lineage and metric views."),
            ("mosaic-ai-icon-full-color.svg", "AI", "Claude reads 40k notes into blockers; a LightGBM risk model explains each score."),
            ("lakebase-icon-full-color.svg", "Lakebase", "Millisecond serving for the app and transactional write-back of seller actions."),
            ("apps-icon-full-color.svg", "App + Genie", "Cockpit, work queue and natural-language Q&amp;A, scoped to each user.")]
    slide("Integrated journey", "From Salesforce raw data to a seller's next action, on one platform",
          '<div class="flow">' + "".join(f'<div class="st"><img src="assets/brand/{ic}" alt=""><div class="n">0{i}</div><h4>{h}</h4><p>{d}</p></div>'
                                         for i, (ic, h, d) in enumerate(flow, 1)) + "</div>"
          + '<div class="insight" style="margin-top:48px"><div class="ih">One platform, one deploy</div><div class="it">One Declarative Automation Bundle deploys it all and one Lakeflow job refreshes it nightly. '
            'Seller actions flow back to the lakehouse, so RevOps can see which interventions save campaigns.</div></div>',
          "\n".join(f"{i}. **{h}**: {d.replace('&amp;', '&')}" for i, (_, h, d) in enumerate(flow, 1))
          + "\n\nOne Declarative Automation Bundle deploys it all. One Lakeflow job refreshes it nightly. Seller actions flow back to the lakehouse.")

    # 6 proof ------------------------------------------------------------------------------------------------------
    bars = _baseline_bars([("Biggest budgets first", bt["baseline_budget_only_lost_budget_flagged_pct"], bt["baseline_budget_only_flag_precision_pct"], False),
                           ("Model risk only", bt["baseline_risk_only_lost_budget_flagged_pct"], bt["baseline_risk_only_flag_precision_pct"], False),
                           ("Revenue at risk (model)", bt["lost_budget_flagged_pct"], bt["flag_precision_pct"], True)])
    kpis6 = [(f"{model_metrics['auc']:.2f}", f"ROC AUC on unseen future data (baseline {model_metrics['lr_auc']:.2f})"),
             (f"{model_metrics['lift']:.1f}×", "stall rate in the top-risk decile vs average"),
             (p(bt['lost_budget_flagged_pct'], 0), "of eventually-lost budget flagged in time"),
             (f"{bt['median_lead_time_days']:.0f} days", "median warning before the loss")]
    slide("Trust the signal", f'The weekly risk list flags <span class="em">{p(bt["lost_budget_flagged_pct"], 0)}</span> of lost budget a median {bt["median_lead_time_days"]:.0f} days ahead',
          '<div class="grid" style="grid-template-columns:repeat(4,1fr)">' + "".join(
              f'<div class="kpi"><div class="num{" lava" if i == 2 else ""}">{a}</div><div class="lab">{b}</div></div>' for i, (a, b) in enumerate(kpis6))
          + f"""</div><div class="grid" style="grid-template-columns:1.1fr 1fr;margin-top:40px;align-items:start">
            <div class="card" style="padding:32px"><div style="font-size:20px;font-weight:700;color:var(--db-navy);margin-bottom:8px">Share of lost budget flagged by a same-size weekly list</div>{bars}</div>
            <ul class="b" style="margin-top:8px">
              <li>Trained on <b>{model_metrics['rows']:,}</b> weekly snapshots; stage, activity and note features are rebuilt as of each week, with a time-based split.</li>
              <li>Top drivers: stage and time open, clean-room measurement, category, sentiment and blockers read from notes, competing networks, seller activity.</li>
              <li>Every score explains itself: “Clean-room closed-loop measurement not yet agreed”, “Notes flag blocker: Measurement / Clean Room”.</li>
            </ul></div>""",
          "\n".join(f"- **{a}** {b}" for a, b in kpis6)
          + f"\n\nSame-size weekly lists, back-tested: biggest budgets flag {p(bt['baseline_budget_only_lost_budget_flagged_pct'], 0)} of lost $ "
            f"({p(bt['baseline_budget_only_flag_precision_pct'], 0)} precision); model risk only {p(bt['baseline_risk_only_lost_budget_flagged_pct'], 0)}; "
            f"revenue at risk (model) **{p(bt['lost_budget_flagged_pct'], 0)}** ({p(bt['flag_precision_pct'], 0)} precision).\n\n"
            f"- Trained on {model_metrics['rows']:,} weekly snapshots; features rebuilt as of each week; time-based split.\n"
            "- Every score explains itself (plain-English drivers).",
          source="Precision = share of flagged campaigns that were later lost. Baseline logistic regression shown for comparison.")

    # 7 value math -------------------------------------------------------------------------------------------------
    minus_repl = gross * rr
    minus_deliv = gross * (1 - rr) * (1 - dr)
    wf = _waterfall([("Budget rescued|25% of flagged saved", gross, "start"),
                     ("Comes back anyway|replacement campaigns", minus_repl, "minus"),
                     ("Normal under-delivery|saved campaigns", minus_deliv, "minus"),
                     ("Net new revenue|per year", recover, "total")], "")
    rows7 = [(f"Lost $ flagged early ({bt['loss_observation_months']:.0f}-month back-test)", f"{m(bt['lost_budget_usd'] * bt['lost_budget_flagged_pct'])} of {m(bt['lost_budget_usd'])}"),
             ("Net at a 15% save rate", f"{m(low)} a year"),
             ("Contribution at 25% (75% margin)", m(recover * 0.75)),
             ("Seller time back (prep halves)", f"{seller_hours:,} h ≈ {m(seller_hours * 95, 1)}"),
             ("Platform run cost to date", "≈ $21 at list price")]
    slide("Quantified impact", f'At a 25% save rate you net <span class="em">{m(recover)}</span> a year after removing what comes back anyway',
          f"""<div class="grid" style="grid-template-columns:1.15fr 1fr;align-items:start">
            <div class="card" style="padding:32px 32px 8px"><div style="font-size:20px;font-weight:700;color:var(--db-navy)">From budget rescued to net new revenue, per year</div>{wf}</div>
            <table class="t"><tr><th style="width:56%">Driver</th><th>Value</th></tr>{"".join(f'<tr><td>{a}</td><td class="hl">{b}</td></tr>' for a, b in rows7)}</table></div>""",
          f"| Step | Annual value |\n|---|---|\n| Budget rescued (25% of flagged) | {m(gross)} |\n| Minus budget that comes back through replacements ({p(rr, 0)}) | −{m(minus_repl)} |\n"
          f"| Minus normal under-delivery ({p(dr, 0)} delivered) | −{m(minus_deliv)} |\n| **Net new media revenue** | **{m(recover)}** |\n\n"
          + "\n".join(f"- {a}: {b}" for a, b in rows7),
          source="Reproducible from the lakehouse: ml.backtest_results, gold.jbp_commit_forecast. The run cost covers the full three-year history, "
                 "40k AI note reads and model training.")

    # 8 governance -------------------------------------------------------------------------------------------------
    gov = [("unity-catalog-icon-full-color.svg", "Least privilege by default", "Sellers see only their region in SQL, Genie and the app. The app asks Unity Catalog, as you, which regions you can see."),
           ("unity-catalog-icon-full-color.svg", "Brand data protected", "Contact email and phone are masked outside leadership and data engineering, and tagged with the account's PII taxonomy."),
           ("mosaic-ai-icon-full-color.svg", "Human in the loop", "AI drafts plans and emails from governed facts only. The seller edits and sends, and every action is logged."),
           ("genie-icon-full-color.svg", "One source of truth", "Commit realization and funnel conversion are defined once, in metric views, and reused by the cockpit, Genie and the deck."),
           ("lakeflow-icon-full-color.svg", "Auditable end to end", "Lineage from Salesforce extract to app table. Model versions and back-tests are tracked in MLflow and Unity Catalog.")]
    slide("Governance", "Built to be trusted by sales, finance and security",
          '<div class="grid" style="grid-template-columns:repeat(5,1fr);gap:24px">' + "".join(
              f'<div class="card" style="padding:36px 32px;min-height:520px"><img class="pico" src="assets/brand/{ic}" alt="" style="width:72px;height:72px"><h3 style="font-size:28px;line-height:1.2">{h}</h3><p style="font-size:21px">{d}</p></div>'
              for ic, h, d in gov) + "</div>"
          + '<div class="insight" style="margin-top:40px"><div class="it">Proven with a real East-region seller identity: the same SQL and the same app calls return East only, other regions are refused, and contact details are masked.</div></div>',
          "\n".join(f"- **{h}:** {d}" for _, h, d in gov) + "\n\nProven with a real East-region seller identity: same SQL and app calls return East only.")

    # 9 plan -------------------------------------------------------------------------------------------------------
    gantt = _gantt([
        ("Production Salesforce feed", "Lakeflow Connect, nightly refresh", [("bar", 0, 2, "Weeks 0–2", "#1B5162")]),
        ("East pilot, 38 sellers", "vs trend-matched control regions", [("bar", 2, 12, "Pilot live: ranked queue, drafts, write-back", "#FF5F46")]),
        ("Playbooks tied to blockers", "Deal Desk, Insights, clean-room starter template", [("bar", 4, 12, "Build and iterate", "#618794")]),
        ("Read-outs and decision", "week 6 leading indicators, week 12 save rate", [("ms", 6, "Leading indicators"), ("ms", 12, "Go / no-go")]),
        ("Roll out to all regions", "commit forecast in QBRs", [("bar", 12, 13, "Scale", "#00A972")]),
    ])
    slide("Next steps", "A 12-week East pilot shows the save rate before you scale",
          gantt + '<div class="decision"><span class="tag">Decision today</span>Approve the East-region pilot and name a RevOps owner for the playbooks.</div>',
          "| Weeks | Milestone | Success measure |\n|---|---|---|\n| 0–2 | Production Salesforce feed (Lakeflow Connect), nightly refresh | Freshness < 24 h |\n"
          "| 2–12 | East pilot (38 sellers) vs trend-matched control regions | Week 6: C3 conversion, days in stage, share of flags actioned |\n"
          "| 4–12 | Playbooks tied to blockers; clean-room starter template | Week 12: save rate and realization vs control |\n"
          "| 12–13 | Go / no-go, roll out to all regions; commit forecast in QBRs | Forecast tracked against actuals monthly |\n\n"
          "**Decision today:** approve the East-region pilot and name a RevOps owner for the playbooks.",
          source="Leading indicators at week 6; realization at week 12, because the model warns about 60 days ahead.")

    # 10 risks -----------------------------------------------------------------------------------------------------
    risks = [("Save rate is an assumption", "Value is shown as a range (15–25%). The pilot measures it against control regions before rollout."),
             ("Adoption: sellers ignore another list", "Regional directors review the queue weekly. Actions are logged, so adoption is visible per seller. Embed in Salesforce in phase 2."),
             ("Model drift as the network changes", "Champion gate on every retrain today. Next: monitoring on scores, a rolling back-test, seller actions as feedback labels."),
             ("Salesforce integration in production", "Swap the extract landing for Lakeflow Connect. The silver contract (Ids, SystemModstamp, deletes) stays."),
             ("Data quality", "Pipeline expectations drop bad records today. Add a quarantine table and alerting in production.")]
    slide("Backup", "Risks and what is not built yet",
          '<table class="t"><tr><th style="width:36%">Risk or gap</th><th>Mitigation</th></tr>'
          + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in risks) + "</table>",
          "| Risk or gap | Mitigation |\n|---|---|\n" + "\n".join(f"| {a} | {b} |" for a, b in risks), cls="white")

    # render ---------------------------------------------------------------------------------------------------------
    total = len(slides)
    html = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>NorthPeak Media+ · Funnel Command Center</title><style>",
            CSS, "</style></head><body>"]
    for i, (kicker, title, body, cls, source) in enumerate(slides, 1):
        if kicker == "cover":
            html.append(f"<section class='s {cls}'>{body}</section>")
            continue
        dark = "dark" in cls
        html.append(f"<section class='s {cls}'><div class='kicker'>{kicker}</div><div class='title'>{title}</div><div class='rule'></div>"
                    f"{body}" + (f"<div class='source'>{source}</div>" if source else "") + foot(i, total, dark) + "</section>")
    html.append("</body></html>")
    import re
    out = ["# NorthPeak Media+: Funnel Command Center (business deck)\n"]
    for i, (kicker, title, body) in enumerate(md, 1):
        out.append(f"## {i}. {re.sub(r'<[^>]+>', '', title).replace('&amp;', '&')}\n\n_{kicker}_\n\n{body}\n")
    return "\n".join(html), "\n".join(out)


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
