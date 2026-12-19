"""
05_render_mockups.py
--------------------
Renders the three Power BI pages as black-theme mockups (1280 x 720) from the real numbers,
as the visual target for the Power BI build. Positions match docs/POWER_BI_BUILD_GUIDE.md.
Also writes outputs/tables/t17_check_values.csv, the values the DAX measures must show.

Run after 03_analysis.py:  python 05_render_mockups.py   (needs playwright + chromium)
"""
from pathlib import Path
import numpy as np
import pandas as pd
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TAB, CLEAN, OUT = ROOT / "outputs" / "tables", ROOT / "data" / "clean", ROOT / "docs" / "mockups"
OUT.mkdir(parents=True, exist_ok=True)
CARD, BORDER, TXT, MUTED, DIM = "#0A0A0A", "#262626", "#FAFAFA", "#A3A3A3", "#737373"
GREEN, RED, ORANGE, BLUE, PURPLE, GREY = "#22C55E", "#EF4444", "#F97316", "#3B82F6", "#A78BFA", "#404040"

yr = pd.read_csv(TAB / "t02_year_summary.csv").set_index("year")
qt = pd.read_csv(TAB / "t03_quarter_attainment.csv")
ra = pd.read_csv(TAB / "t01_rep_quarter_attainment.csv")
fun = pd.read_csv(TAB / "t05_stage_conversion.csv")
src = pd.read_csv(TAB / "t06_lead_source.csv")
db = pd.read_csv(TAB / "t08_discount_win_rate.csv")
fb = pd.read_csv(TAB / "t11_forecast_bias.csv")
slp = pd.read_csv(TAB / "t12_slips_win_rate.csv")
cov = pd.read_csv(TAB / "t14_q1_2026_pipeline.csv").iloc[0]
o = pd.read_csv(CLEAN / "fact_opportunities.csv")
sh = pd.read_csv(CLEAN / "fact_stage_history.csv")
reps = pd.read_csv(CLEAN / "dim_rep.csv")
STAGES = ["Prospecting", "Discovery", "Demo", "Proposal", "Negotiation"]
money = lambda v: (f"${v / 1e6:.2f}M" if abs(v) >= 1e6 else f"${v / 1e3:,.1f}K") if v >= 0 else "-" + money(-v)
y4, y5 = yr.loc[2024], yr.loc[2025]
f24 = fun[fun.created_year == 2024].set_index("from_stage")
f25 = fun[fun.created_year == 2025].set_index("from_stage")
S = src.set_index("lead_source")
med = sh[(sh.is_current == 0) & sh.created_year.isin([2024, 2025])].groupby(["created_year", "stage"]).days_in_stage.median().unstack()[STAGES]
c25 = o[o.created_year == 2025]
created_growth = len(c25) / len(o[o.created_year == 2024]) - 1
win_created = (o[(o.created_year == 2025) & (o.status != "Open")].status == "Won").mean()
over = fb[(fb.week == 1) & (fb.bias > .15)]
check = []


def ck(page, measure, value, fmt):
    check.append(dict(page=page, measure=measure, value=value, shown=fmt))


def card(x, y, w, h, inner, title=None, pad=14):
    t = f"<div style='font-size:13px;font-weight:600;margin-bottom:8px'>{title}</div>" if title else ""
    return (f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{CARD};border:1px solid {BORDER};"
            f"border-radius:12px;padding:{pad}px;box-sizing:border-box;overflow:hidden'>{t}{inner}</div>")


def kpi(x, y, w, h, label, value, sub, col):
    return card(x, y, w, h, f"<div style='font-size:12px;color:{MUTED}'>{label}</div><div style='font-size:28px;font-weight:700;margin:6px 0 4px'>{value}</div>"
                            f"<div style='font-size:12px;color:{col}'>{sub}</div>")


def legend(items):
    return f"<div style='display:flex;gap:14px;font-size:11px;color:{MUTED};margin-bottom:4px'>" + "".join(
        f"<span><span style='display:inline-block;width:9px;height:9px;border-radius:2px;background:{c};margin-right:5px'></span>{n}</span>" for n, c in items) + "</div>"


def bars(groups, series, w, h, ymax, yfmt, labfmt=None, ticks=4, left=42):
    """groups: x labels; series: [(name, color or list, values)] side by side"""
    top, bottom = 14, 24
    Y = lambda v: top + (1 - v / ymax) * (h - top - bottom)
    gw = (w - left - 6) / len(groups)
    n = len(series)
    bw = gw * .72 / n
    g = []
    for k in range(ticks + 1):
        v = ymax * k / ticks
        g.append(f"<line x1='{left}' x2='{w}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='#1F1F1F'/><text x='{left - 6}' y='{Y(v) + 4:.1f}' fill='{DIM}' font-size='10' text-anchor='end'>{yfmt(v)}</text>")
    for i, gl in enumerate(groups):
        x0 = left + i * gw + gw * .14
        for j, ser in enumerate(series):
            nm, col, vals = ser[:3]
            custom = ser[3] if len(ser) > 3 else None
            v = vals[i]
            if v is None or (isinstance(v, float) and np.isnan(v)):
                continue
            c = col[i] if isinstance(col, list) else col
            x = x0 + j * bw
            g.append(f"<rect x='{x:.1f}' y='{Y(v):.1f}' width='{bw - 2:.1f}' height='{Y(0) - Y(v):.1f}' rx='2' fill='{c}'/>")
            if custom:
                g.append(f"<text x='{x + bw / 2 - 1:.1f}' y='{Y(v) - 5:.1f}' fill='{c}' font-size='10.5' font-weight='600' text-anchor='middle'>{custom[i]}</text>")
            elif labfmt:
                g.append(f"<text x='{x + bw / 2 - 1:.1f}' y='{Y(v) - 4:.1f}' fill='{TXT}' font-size='9.5' text-anchor='middle'>{labfmt(v)}</text>")
        g.append(f"<text x='{left + i * gw + gw / 2:.1f}' y='{h - 6}' fill='{DIM}' font-size='10' text-anchor='middle'>{gl}</text>")
    return f"<svg width='{w}' height='{h}'>{''.join(g)}</svg>"


def header(active):
    pills = "".join(f"<div style='padding:7px 16px;border-radius:999px;font-size:12px;{'background:#FAFAFA;color:#000;font-weight:600' if p == active else f'border:1px solid {BORDER};color:{MUTED}'}'>{p}</div>"
                    for p in ["Overview", "Pipeline", "Forecast"])
    return card(16, 12, 1248, 60, f"""<div style='display:flex;justify-content:space-between;align-items:center;height:100%'>
      <div><div style='font-size:17px;font-weight:700;letter-spacing:.02em'>COBALT ROUTE <span style='color:{DIM}'>|</span> SALES PIPELINE &amp; FORECAST</div>
      <div style='font-size:11px;color:{DIM};margin-top:2px'>Simulated Salesforce data &middot; deals created Jul 2023 - Dec 2025</div></div>
      <div style='display:flex;gap:8px'>{pills}</div></div>""", pad=12)


def slicer(x, label, value, w=150):
    return (f"<div style='position:absolute;left:{x}px;top:82px;width:{w}px;height:34px;border:1px solid {BORDER};border-radius:8px;background:{CARD};"
            f"box-sizing:border-box;padding:8px 12px;font-size:12px;color:{MUTED}'>{label} <b style='color:{TXT}'>{value}</b> &#9662;</div>")


def pill(s):
    sty = {"Critical": "background:#3F1414;color:#F87171;border:1px solid #7F1D1D", "Review": "background:#3B2410;color:#FB923C;border:1px solid #7C2D12",
           "OK": "background:#052E16;color:#4ADE80;border:1px solid #166534"}[s]
    return f"<span style='padding:3px 10px;border-radius:999px;font-size:11px;font-weight:600;{sty}'>{s}</span>"


def page(body):
    return (f"<html><head><style>body{{margin:0;width:1280px;height:720px;background:#000;color:{TXT};font-family:Inter,'Segoe UI',sans-serif;position:relative;overflow:hidden}}"
            f"</style></head><body>{body}<div style='position:absolute;left:16px;bottom:4px;font-size:10px;color:{DIM}'>Simulated dataset. Figures are produced by the project's Python/SQL and match the Power BI measures.</div></body></html>")


# =================================================================== PAGE 1 OVERVIEW (Year 2025)
pages = {}
body = header("Overview") + slicer(16, "Year", "2025", 120) + slicer(148, "Segment", "All", 150)
k = [("Bookings", money(y5.bookings_usd), f"{y5.bookings_usd / y4.bookings_usd - 1:+.1%} vs PY", GREEN),
     ("Quota attainment", f"{y5.attainment:.1%}", f"PY {y4.attainment:.1%}", RED),
     ("Win rate", f"{y5.win_rate:.1%}", f"{y5.win_rate_incl_stale:.1%} counting stale deals as lost", ORANGE),
     ("Average won deal", money(y5.avg_deal_usd), f"{y5.avg_deal_usd / y4.avg_deal_usd - 1:+.1%} vs PY", RED),
     ("Median sales cycle", f"{y5.median_cycle_days:.0f} days", f"PY {y4.median_cycle_days:.0f} days", MUTED)]
for i, (a, b, c, d) in enumerate(k):
    body += kpi(16 + i * 252, 126, 240, 100, a, b, c, d)
ck("Overview (Year 2025)", "Bookings", y5.bookings_usd, money(y5.bookings_usd))
ck("Overview (Year 2025)", "Bookings YoY %", y5.bookings_usd / y4.bookings_usd - 1, f"{y5.bookings_usd / y4.bookings_usd - 1:+.1%}")
ck("Overview (Year 2025)", "Quota", y5.quota_usd, money(y5.quota_usd))
ck("Overview (Year 2025)", "Attainment", y5.attainment, f"{y5.attainment:.1%}")
ck("Overview (Year 2024)", "Attainment", y4.attainment, f"{y4.attainment:.1%}")
ck("Overview (Year 2025)", "Win Rate", y5.win_rate, f"{y5.win_rate:.1%}")
ck("Overview (Year 2025)", "Win Rate incl Stale", y5.win_rate_incl_stale, f"{y5.win_rate_incl_stale:.1%}")
ck("Overview (Year 2025)", "Avg Won Deal", y5.avg_deal_usd, money(y5.avg_deal_usd))
ck("Overview (Year 2025)", "Median Cycle Days", y5.median_cycle_days, f"{y5.median_cycle_days:.0f}")
# bookings vs quota, 8 quarters
col = [GREEN if a >= 1 else (ORANGE if a >= .85 else RED) for a in qt.attainment]
ch = bars(list(qt.quarter), [("Quota", GREY, list(qt.quota_usd / 1e6)), ("Bookings", col, list(qt.bookings_usd / 1e6), [f"{a:.0%}" for a in qt.attainment])], 748, 190, 2.4, lambda v: f"${v:.1f}M")
labs = "".join(f"<span style='display:inline-block;width:{(748 - 48) / 8:.1f}px;text-align:center;color:{c};font-size:11px;font-weight:600'>{a:.0%}</span>"
               for a, c in zip(qt.attainment, col))
body += card(16, 238, 776, 244, legend([("Quota", GREY), ("Bookings (label = attainment)", GREEN)]) + ch,
             "Bookings vs quota by quarter (all years: ignores the Year slicer)")
# rep table 2025
r25 = ra[ra.year == 2025].groupby(["rep_name", "rep_id"])[["bookings_usd", "quota_usd"]].sum().reset_index()
r25["att"] = r25.bookings_usd / r25.quota_usd
r25 = r25.merge(reps[["rep_id", "segment", "segment_order"]], on="rep_id").sort_values("att", ascending=False)
rows = f"<div style='display:flex;font-size:11px;color:{DIM};height:24px;align-items:center'><div style='width:120px'>Rep</div><div style='width:84px'>Segment</div><div style='width:76px;text-align:right'>Bookings</div><div style='width:70px;text-align:right'>Quota</div><div style='width:80px;text-align:right'>Attainment</div></div>"
for r in r25.itertuples():
    c = GREEN if r.att >= 1 else (ORANGE if r.att >= .85 else RED)
    rows += (f"<div style='display:flex;font-size:12px;height:31.5px;align-items:center;border-top:1px solid #1A1A1A'><div style='width:120px'>{r.rep_name}</div>"
             f"<div style='width:84px;color:{MUTED}'>{r.segment}</div><div style='width:76px;text-align:right'>{money(r.bookings_usd)}</div>"
             f"<div style='width:70px;text-align:right;color:{MUTED}'>{money(r.quota_usd)}</div><div style='width:80px;text-align:right;color:{c};font-weight:600'>{r.att:.0%}</div></div>")
body += card(804, 238, 460, 466, rows, "Quota attainment by rep, 2025")
# attention list
dp_now, dp_pre = f25.conversion["Demo"], f24.conversion["Demo"]
att = [("Q1 2026: expected bookings vs quota", f"{cov.expected_vs_quota:.1%} ({money(cov.gap_usd)} gap)", "Critical"),
       ("Stale pipeline (open, close date passed)", f"{money(cov.stale_usd)} · {int(cov.stale_deals)} deals", "Critical"),
       ("Demo → Proposal conversion (2025 deals)", f"{dp_now:.1%} ({(dp_now - dp_pre) * 100:+.1f} pts)", "Review"),
       ("Outbound share of new deals (2025)", f"{S.share_2025['Outbound']:.1%}", "Review"),
       ("Reps over-committing by more than 15%", f"{len(over)} reps", "Review")]
rows = "".join(f"<div style='display:flex;align-items:center;justify-content:space-between;height:32px;border-bottom:1px solid #1A1A1A;font-size:12.5px'>"
               f"<span>{a}</span><span style='display:flex;gap:14px;align-items:center'><span style='color:{MUTED}'>{b}</span>{pill(c)}</span></div>" for a, b, c in att)
body += card(16, 494, 776, 210, rows, "Management attention")
for a, b, c in att:
    ck("Overview", "Attention: " + a, b, c)
pages["page1_overview"] = page(body)

# =================================================================== PAGE 2 PIPELINE (created 2025)
body = header("Pipeline") + slicer(16, "Created year", "2025", 150) + slicer(178, "Segment", "All", 150) + slicer(340, "Lead source", "All", 150)
k = [("Deals created", f"{len(c25):,}", f"{created_growth:+.1%} vs 2024", BLUE),
     ("Win rate, created → won", f"{win_created:.1%}", "closed deals only", MUTED),
     ("Demo → Proposal", f"{dp_now:.1%}", f"{(dp_now - dp_pre) * 100:+.1f} pts vs 2024", RED),
     ("Outbound share of new deals", f"{S.share_2025['Outbound']:.0%}", f"{S.share_2024['Outbound']:.0%} in 2024", ORANGE)]
for i, (a, b, c, d) in enumerate(k):
    body += kpi(16 + i * 314, 126, 306, 96, a, b, c, d)
ck("Pipeline (Created 2025)", "Deals Created", len(c25), f"{len(c25):,}")
ck("Pipeline (Created 2025)", "Win Rate Created to Won", win_created, f"{win_created:.1%}")
ck("Pipeline (Created 2025)", "Demo to Proposal", dp_now, f"{dp_now:.1%}")
ch = bars([f"{s[:4]}→{t[:4]}" if False else s for s, t in zip(STAGES, STAGES[1:] + ["Won"])],
          [("2024 deals", "#525252", [f24.conversion[s] * 100 for s in STAGES]), ("2025 deals", BLUE, [f25.conversion[s] * 100 for s in STAGES])],
          592, 190, 100, lambda v: f"{v:.0f}%", lambda v: f"{v:.0f}%")
body += card(16, 234, 620, 250, legend([("2024 deals", "#525252"), ("Selected year (2025)", BLUE)]) + ch, "Stage conversion: share that moves to the next stage")
for s in STAGES:
    ck("Pipeline (Created 2025)", f"Conversion from {s}", f25.conversion[s], f"{f25.conversion[s]:.1%}")
ch = bars(STAGES, [("2024", "#525252", list(med.loc[2024])), ("2025", ORANGE, list(med.loc[2025]))], 588, 190, 24, lambda v: f"{v:.0f}d", lambda v: f"{v:.0f}")
body += card(648, 234, 616, 250, legend([("2024 deals", "#525252"), ("Selected year (2025)", ORANGE)]) + ch, "Median days in each stage (completed stages)")
for s in STAGES:
    ck("Pipeline (Created 2025)", f"Median Days in {s}", med.loc[2025, s], f"{med.loc[2025, s]:.1f}")
# lead source table follows the Created year slicer (2025)
_c = o[(o.status != "Open") & (o.created_year == 2025)]
src = pd.DataFrame([dict(lead_source=s, share_2025=(c25.lead_source == s).mean(),
                         demo_to_proposal=(_c[_c.lead_source == s].highest_stage_order >= 4).sum() / (_c[_c.lead_source == s].highest_stage_order >= 3).sum(),
                         win_rate=(_c[_c.lead_source == s].status == "Won").mean()) for s in ["Inbound", "Outbound", "Partner", "Event"]])
rows = f"<div style='display:flex;font-size:11px;color:{DIM};height:24px;align-items:center'><div style='width:150px'>Lead source</div><div style='width:120px;text-align:right'>Share of new deals</div><div style='width:140px;text-align:right'>Demo → Proposal</div><div style='width:140px;text-align:right'>Win rate</div></div>"
for r in src.sort_values("win_rate", ascending=False).itertuples():
    c = RED if r.lead_source == "Outbound" else TXT
    rows += (f"<div style='display:flex;font-size:12.5px;height:34px;align-items:center;border-top:1px solid #1A1A1A'><div style='width:150px;color:{c}'>{r.lead_source}</div>"
             f"<div style='width:120px;text-align:right'>{r.share_2025:.0%}</div><div style='width:140px;text-align:right;color:{c}'>{r.demo_to_proposal:.1%}</div>"
             f"<div style='width:140px;text-align:right;color:{c}'>{r.win_rate:.1%}</div></div>")
body += card(16, 496, 620, 208, rows, "Lead source quality (selected created year)")
for r in src.itertuples():
    ck("Pipeline (Created 2025)", f"{r.lead_source}: Share / Demo to Proposal / Win Rate", f"{r.share_2025:.4f} / {r.demo_to_proposal:.4f} / {r.win_rate:.4f}", f"{r.share_2025:.1%} / {r.demo_to_proposal:.1%} / {r.win_rate:.1%}")
segs = ["SMB", "Mid-Market", "Enterprise"]
D = db.set_index(["segment", "discount_band"])
ser = [(b, c, [D.win_rate.get((s, b), np.nan) * 100 for s in segs]) for b, c in zip(["0-10%", "10-20%", "20%+"], [GREEN, ORANGE, RED])]
ch = bars(segs, ser, 588, 148, 100, lambda v: f"{v:.0f}%", lambda v: f"{v:.0f}%")
body += card(648, 496, 616, 208, legend([("0-10%", GREEN), ("10-20%", ORANGE), ("20%+", RED)]) + ch, "Win rate after Negotiation, by discount (deals created 2024-2025)")
for (s, b), r in D.iterrows():
    ck("Pipeline (discount visual, 2024-2025)", f"Win rate {s} {b}", r.win_rate, f"{r.win_rate:.1%} (n={int(r.deals)})")
pages["page2_pipeline"] = page(body)

# =================================================================== PAGE 3 FORECAST
body = header("Forecast") + slicer(16, "Segment", "All", 150)
k = [("Q1 2026 quota", money(cov.quota_usd), "all reps", MUTED),
     ("Open pipeline closing Q1 2026", money(cov.pipeline_usd), f"{cov.coverage:.1f}x coverage", GREEN),
     ("Expected bookings (2025 win rates)", money(cov.expected_usd), f"{cov.expected_vs_quota:.1%} of quota · gap {money(cov.gap_usd)}", RED),
     ("Stale pipeline", money(cov.stale_usd), f"{int(cov.stale_deals)} deals · excluded above", ORANGE)]
for i, (a, b, c, d) in enumerate(k):
    body += kpi(16 + i * 314, 126, 306, 96, a, b, c, d)
for nm, v, f in [("Q1 2026 Quota", cov.quota_usd, money(cov.quota_usd)), ("Q1 2026 Pipeline", cov.pipeline_usd, money(cov.pipeline_usd)),
                 ("Q1 2026 Coverage", cov.coverage, f"{cov.coverage:.2f}x"), ("Q1 2026 CRM Weighted", cov.crm_weighted_usd, money(cov.crm_weighted_usd)),
                 ("Q1 2026 Expected", cov.expected_usd, money(cov.expected_usd)), ("Q1 2026 Expected %", cov.expected_vs_quota, f"{cov.expected_vs_quota:.1%}"),
                 ("Stale Pipeline", cov.stale_usd, money(cov.stale_usd)), ("Stale Deals", cov.stale_deals, f"{int(cov.stale_deals)}")]:
    ck("Forecast (Segment All)", nm, v, f)
vals = [cov.quota_usd, cov.pipeline_usd, cov.crm_weighted_usd, cov.expected_usd]
ch = bars(["Quota", "Open pipeline", "CRM-weighted", "Expected"], [("v", [GREY, BLUE, PURPLE, ORANGE], [v / 1e6 for v in vals])], 592, 190, 5, lambda v: f"${v:.0f}M",
          lambda v: f"${v:.2f}M")
body += card(16, 234, 620, 250, f"<div style='font-size:11px;color:{MUTED};margin-bottom:4px'>Expected = each open deal x the win rate 2025 deals reached from the same stage and segment</div>" + ch,
             "Q1 2026: what the open pipeline is really worth")
f1 = fb[fb.week == 1].sort_values("bias", ascending=False)
mx = .45
rows = ""
for r in f1.itertuples():
    wpx = abs(r.bias) / mx * 200
    c = RED if r.bias > .15 else (ORANGE if r.bias < -.10 else "#525252")
    bar = f"<div style='position:absolute;left:{330 if r.bias >= 0 else 330 - wpx}px;width:{wpx:.0f}px;height:16px;border-radius:3px;background:{c}'></div>"
    lab = f"<div style='position:absolute;left:{(336 + wpx) if r.bias >= 0 else (300 - wpx)}px;font-size:11.5px;color:{c if c != '#525252' else MUTED}'>{r.bias:+.0%}</div>"
    rows += f"<div style='position:relative;height:31px;display:flex;align-items:center'><div style='width:120px;font-size:12px;color:{MUTED}'>{r.rep_name}</div>{bar}{lab}</div>"
    ck("Forecast", f"Forecast Bias W1: {r.rep_name}", r.bias, f"{r.bias:+.1%}")
rows += f"<div style='position:absolute;left:344px;top:44px;width:1px;height:380px;background:{BORDER}'></div>"
body += card(648, 234, 616, 470, rows + f"<div style='font-size:10px;color:{DIM};margin-top:6px'>Week-1 commit vs actual bookings, 2024-2025. Red = over-commits more than 15%</div>",
             "Forecast bias by rep (week 1)")
ch = bars(list(slp.slips), [("w", [GREEN, ORANGE, RED], list(slp.win_rate * 100))], 592, 150, 100, lambda v: f"{v:.0f}%", lambda v: f"{v:.0f}%")
body += card(16, 496, 620, 208, f"<div style='font-size:11px;color:{MUTED};margin-bottom:4px'>Times the close date was pushed out (deals that reached Proposal, created 2024-2025)</div>" + ch,
             "Win rate by close-date slips")
for r in slp.itertuples():
    ck("Forecast", f"Win rate, slips {r.slips}", r.win_rate, f"{r.win_rate:.1%} ({r.deals} deals)")
pages["page3_forecast"] = page(body)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
    for name, html in pages.items():
        f = OUT / f"{name}.html"
        f.write_text(html)
        pg.goto(f.as_uri())
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(OUT / f"{name}.png"))
        f.unlink()
    b.close()
pd.DataFrame(check).to_csv(TAB / "t17_check_values.csv", index=False)
print(pd.DataFrame(check)[["page", "measure", "shown"]].to_string())
