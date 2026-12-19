"""
03_analysis.py
--------------
Answers the five revenue-operations questions from the clean star schema and writes
result tables, charts and outputs/findings.md (every number computed here).

Definitions (identical in SQL and DAX):
  bookings              = amount (USD, after discount) of Closed Won deals, by close date
  quota attainment      = bookings / quota
  win rate              = won / (won + lost), deals closed in the period (open and stale deals excluded)
  stage conversion      = of closed deals that reached a stage, share that reached the next one (by created year)
  days in stage         = median days of completed stage visits (by created year)
  pipeline coverage     = open pipeline with a close date in the quarter, measured on the quarter's first day / quarter quota
  expected bookings     = open pipeline x the 2025 win rate from each deal's current stage, by segment
  slip                  = the close date was moved later while the deal was open
  forecast bias         = week-1 commit / actual bookings - 1

Run:  python 03_analysis.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CLEAN, TAB, CH = ROOT / "data" / "clean", ROOT / "outputs" / "tables", ROOT / "outputs" / "charts"
TAB.mkdir(parents=True, exist_ok=True)
CH.mkdir(parents=True, exist_ok=True)

o = pd.read_csv(CLEAN / "fact_opportunities.csv", parse_dates=["created_date", "close_date"])
q = pd.read_csv(CLEAN / "fact_quota.csv", parse_dates=["quarter_start"])
reps = pd.read_csv(CLEAN / "dim_rep.csv")
sh = pd.read_csv(CLEAN / "fact_stage_history.csv")
fc = pd.read_csv(CLEAN / "fact_forecast.csv", parse_dates=["quarter_start"])
snap = pd.read_csv(CLEAN / "fact_pipeline_snapshot.csv", parse_dates=["quarter_start"])
NAME = reps.set_index("rep_id").rep_name
SEGS = ["SMB", "Mid-Market", "Enterprise"]
STAGES = ["Prospecting", "Discovery", "Demo", "Proposal", "Negotiation"]
o["close_qs"] = o.close_date.dt.to_period("Q").dt.start_time
o["close_year"] = o.close_date.dt.year
closed = o[o.status != "Open"]
won = o[o.status == "Won"]


def save(df, name):
    df.to_csv(TAB / f"{name}.csv", index=False)
    return df


# ======================================================================= Q1: are we hitting the number?
bk = won.groupby(["rep_id", "close_qs"]).amount_usd.sum()
q["bookings_usd"] = [bk.get((r, s), 0.0) for r, s in zip(q.rep_id, q.quarter_start)]
q["attainment"] = q.bookings_usd / q.quota_usd
q["year"] = q.quarter_start.dt.year
q["rep_name"] = q.rep_id.map(NAME)
save(q[q.year <= 2025].round({"quota_usd": 2, "bookings_usd": 2, "attainment": 4}), "t01_rep_quarter_attainment")
yr = q[q.year <= 2025].groupby("year").agg(bookings_usd=("bookings_usd", "sum"), quota_usd=("quota_usd", "sum"),
                                         reps_at_quota=("attainment", lambda s: (s >= 1).mean()))
yr["attainment"] = yr.bookings_usd / yr.quota_usd
wr = closed[closed.close_year.isin([2024, 2025])].groupby("close_year")
yr["win_rate"] = wr.status.apply(lambda s: (s == "Won").mean())
yr["deals_created"] = o[o.created_year.isin([2024, 2025])].groupby("created_year").size()
yr["deals_won"] = won.groupby("close_year").size()
yr["avg_deal_usd"] = won.groupby("close_year").amount_usd.mean()
yr["median_cycle_days"] = won.groupby("close_year").cycle_days.median()
# stale deals are lost deals nobody closed out: counting them as lost gives the honest win rate
stl = o[(o.is_stale == 1)].groupby("close_year").size()
yr["stale_deals"] = stl.reindex(yr.index).fillna(0).astype(int)
yr["win_rate_incl_stale"] = yr.deals_won / (closed[closed.close_year.isin([2024, 2025])].groupby("close_year").size() + yr.stale_deals)
save(yr.reset_index().round(4), "t02_year_summary")
qt = q[q.year <= 2025].groupby("quarter_start")[["bookings_usd", "quota_usd"]].sum()
qt["attainment"] = qt.bookings_usd / qt.quota_usd
qt = qt.reset_index()
qt["quarter"] = qt.quarter_start.dt.year.astype(str) + " Q" + qt.quarter_start.dt.quarter.astype(str)
save(qt.round({"bookings_usd": 2, "quota_usd": 2, "attainment": 4}), "t03_quarter_attainment")
seg_yr = q[q.year <= 2025].assign(segment=q.rep_id.map(reps.set_index("rep_id").segment)).groupby(["segment", "year"])[["bookings_usd", "quota_usd"]].sum()
seg_yr["attainment"] = seg_yr.bookings_usd / seg_yr.quota_usd
save(seg_yr.reset_index().round(4), "t04_segment_attainment")

# ======================================================================= Q2: where do deals stall or drop out?
fun = []
for y in [2024, 2025]:
    c = closed[closed.created_year == y]
    for k in range(1, 6):
        fun.append(dict(created_year=y, from_stage=STAGES[k - 1], to_stage=(STAGES + ["Closed Won"])[k],
                        reached=int((c.highest_stage_order >= k).sum()), advanced=int((c.highest_stage_order >= k + 1).sum())))
fun = pd.DataFrame(fun)
fun["conversion"] = fun.advanced / fun.reached
save(fun.round(4), "t05_stage_conversion")
src = []
for s in ["Inbound", "Outbound", "Partner", "Event"]:
    c = closed[(closed.lead_source == s) & closed.created_year.isin([2024, 2025])]
    src.append(dict(lead_source=s, closed_deals=len(c), demo_to_proposal=(c.highest_stage_order >= 4).sum() / (c.highest_stage_order >= 3).sum(),
                    win_rate=(c.status == "Won").mean(), share_2024=(o[o.created_year == 2024].lead_source == s).mean(),
                    share_2025=(o[o.created_year == 2025].lead_source == s).mean()))
src = save(pd.DataFrame(src).round(4), "t06_lead_source")
done = sh[(sh.is_current == 0) & sh.created_year.isin([2024, 2025])].copy()
done["segment"] = done.rep_id.map(reps.set_index("rep_id").segment)
dis = done.groupby(["segment", "created_year", "stage"]).days_in_stage.median().unstack()[STAGES].reset_index()
save(dis.round(1), "t07_days_in_stage")

# ======================================================================= Q3: do discounts win deals?
neg = closed[(closed.highest_stage_order >= 5) & closed.created_year.isin([2024, 2025])]
db = neg.groupby(["segment", "discount_band"]).agg(deals=("opp_id", "size"), win_rate=("status", lambda s: (s == "Won").mean())).reset_index()
save(db.round(4), "t08_discount_win_rate")
prop = closed[(closed.highest_stage_order >= 4) & closed.close_year.isin([2024, 2025])]
qe = prop.groupby("is_quarter_end_close").agg(deals=("opp_id", "size"), avg_discount=("discount_pct", "mean"),
                                              win_rate=("status", lambda s: (s == "Won").mean())).reset_index()
save(qe.round(4), "t09_quarter_end_discount")
rd = prop.groupby(["rep_id"]).agg(deals=("opp_id", "size"), avg_discount=("discount_pct", "mean"),
                                  win_rate=("status", lambda s: (s == "Won").mean())).reset_index()
rd["segment"] = rd.rep_id.map(reps.set_index("rep_id").segment)
rd["segment_avg_discount"] = rd.segment.map(prop.groupby("segment").discount_pct.mean())
rd["discount_vs_segment_pts"] = (rd.avg_discount - rd.segment_avg_discount) * 100
rd["rep_name"] = rd.rep_id.map(NAME)
save(rd.round(4), "t10_rep_discount")
w25 = won[won.close_year == 2025]
over15 = w25[w25.discount_pct > .15]
given_away = float((over15.list_amount_usd * (over15.discount_pct - .15)).sum())

# ======================================================================= Q4: can we trust the forecast?
fc["bookings_usd"] = [bk.get((r, s), 0.0) for r, s in zip(fc.rep_id, fc.quarter_start)]
fb = fc.groupby(["rep_id", "week"])[["commit_usd", "bookings_usd"]].sum().reset_index()
fb["bias"] = fb.commit_usd / fb.bookings_usd - 1
fb["rep_name"] = fb.rep_id.map(NAME)
save(fb.round(4), "t11_forecast_bias")
team_fc = fc.groupby("week")[["commit_usd", "bookings_usd"]].sum()
team_fc["bias"] = team_fc.commit_usd / team_fc.bookings_usd - 1
sl = closed[(closed.highest_stage_order >= 4) & closed.created_year.isin([2024, 2025])].assign(slips=lambda d: d.slip_count.clip(upper=2))
slp = sl.groupby("slips").agg(deals=("opp_id", "size"), win_rate=("status", lambda s: (s == "Won").mean())).reset_index()
slp["slips"] = slp.slips.map({0: "0", 1: "1", 2: "2 or more"})
save(slp.round(4), "t12_slips_win_rate")

# ======================================================================= Q5: is there enough pipeline for Q1 2026?
c25 = closed[closed.created_year == 2025]
stage_win = []
for sgm in SEGS:
    for k, st in enumerate(STAGES, start=1):
        c = c25[(c25.segment == sgm) & (c25.highest_stage_order >= k)]
        stage_win.append(dict(segment=sgm, stage=st, deals=len(c), win_rate_from_stage=(c.status == "Won").mean()))
stage_win = pd.DataFrame(stage_win)
save(stage_win.round(4), "t13_win_rate_from_stage")
SW = stage_win.set_index(["segment", "stage"]).win_rate_from_stage
op_live = o[(o.status == "Open") & (o.is_stale == 0)].copy()
op_live["hist_win_rate"] = [SW[(s, st)] for s, st in zip(op_live.segment, op_live.current_stage)]
op_live["expected_usd"] = op_live.amount_usd * op_live.hist_win_rate
q1 = op_live[(op_live.close_date >= "2026-01-01") & (op_live.close_date <= "2026-03-31")]
quota_q1 = q[q.quarter_start == "2026-01-01"].quota_usd.sum()
slipped2 = q1[q1.slip_count >= 2].amount_usd.sum()
cov = dict(quota_usd=quota_q1, pipeline_usd=q1.amount_usd.sum(), crm_weighted_usd=q1.weighted_amount_usd.sum(), expected_usd=q1.expected_usd.sum(),
           deals=len(q1), deals_no_amount=int(q1.amount_usd.isna().sum()), slipped_twice_usd=slipped2,
           stale_deals=int(o.is_stale.sum()), stale_usd=o[o.is_stale == 1].amount_usd.sum(), open_usd_incl_stale=o[o.status == "Open"].amount_usd.sum())
cov["coverage"] = cov["pipeline_usd"] / quota_q1
cov["crm_weighted_coverage"] = cov["crm_weighted_usd"] / quota_q1
cov["expected_vs_quota"] = cov["expected_usd"] / quota_q1
cov["gap_usd"] = quota_q1 - cov["expected_usd"]
save(pd.DataFrame([cov]).round(4), "t14_q1_2026_pipeline")
cr = q1.groupby("segment").agg(pipeline_usd=("amount_usd", "sum"), expected_usd=("expected_usd", "sum")).reindex(SEGS)
cr["quota_usd"] = q[q.quarter_start == "2026-01-01"].assign(segment=lambda d: d.rep_id.map(reps.set_index("rep_id").segment)).groupby("segment").quota_usd.sum()
cr["coverage"] = cr.pipeline_usd / cr.quota_usd
cr["expected_vs_quota"] = cr.expected_usd / cr.quota_usd
save(cr.reset_index().round(4), "t15_q1_2026_by_segment")
m = snap.merge(q, on=["rep_id", "quarter_start"])
m = m[m.year <= 2025]
m["coverage"] = m.pipeline_usd / m.quota_usd
m["band"] = pd.cut(m.coverage, [0, 2, 3, 99], labels=["under 2x", "2x-3x", "3x+"])
cvb = m.groupby("band", observed=True).agg(rep_quarters=("attainment", "size"), avg_attainment=("attainment", "mean"),
                                           hit_quota=("attainment", lambda s: (s >= 1).mean())).reset_index()
save(cvb.round(4), "t16_coverage_vs_attainment")

# ======================================================================= charts
BG, CARD, TXT, MUT, GRID = "#000000", "#0A0A0A", "#FAFAFA", "#A3A3A3", "#262626"
BLUE, GREEN, ORANGE, RED, PURPLE = "#3B82F6", "#22C55E", "#F97316", "#EF4444", "#A78BFA"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": CARD, "axes.edgecolor": GRID, "axes.labelcolor": MUT, "text.color": TXT,
                     "xtick.color": MUT, "ytick.color": MUT, "grid.color": GRID, "font.family": "Inter", "font.size": 11,
                     "axes.titleweight": "bold", "axes.titlesize": 14, "axes.spines.top": False, "axes.spines.right": False})
M = lambda v: (f"${v / 1e6:.2f}M" if abs(v) >= 1e6 else f"${v / 1e3:,.0f}K") if v >= 0 else "-" + M(-v)

fig, ax = plt.subplots(figsize=(12, 5))
x = np.arange(len(qt))
ax.bar(x - .2, qt.quota_usd / 1e6, .38, color="#404040", label="Quota")
ax.bar(x + .2, qt.bookings_usd / 1e6, .38, color=[GREEN if a >= 1 else (ORANGE if a >= .85 else RED) for a in qt.attainment], label="Bookings")
for i, a in enumerate(qt.attainment):
    ax.text(i + .2, qt.bookings_usd[i] / 1e6 + .03, f"{a:.0%}", ha="center", fontsize=10)
ax.set_xticks(x, qt.quarter); ax.set_ylabel("$M"); ax.grid(axis="y", alpha=.6); ax.legend(frameon=False, loc="upper left")
ax.set_title(f"Quota attainment: {yr.attainment[2024]:.0%} in 2024, {yr.attainment[2025]:.0%} in 2025")
fig.tight_layout(); fig.savefig(CH / "01_bookings_vs_quota.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 4.8))
lab = [f"{a} → {b}" for a, b in zip(fun[fun.created_year == 2024].from_stage, fun[fun.created_year == 2024].to_stage)]
for i, (y, col) in enumerate([(2024, "#525252"), (2025, BLUE)]):
    v = fun[fun.created_year == y].conversion.values
    ax.bar(np.arange(5) + (i - .5) * .38, v * 100, .38, color=col, label=f"Deals created in {y}")
    for j, vv in enumerate(v):
        ax.text(j + (i - .5) * .38, vv * 100 + 1.2, f"{vv:.0%}", ha="center", fontsize=9.5)
ax.set_xticks(range(5), lab, fontsize=10); ax.set_ylabel("% that move to the next stage"); ax.set_ylim(0, 100); ax.grid(axis="y", alpha=.6)
ax.legend(frameon=False); ax.set_title("Stage conversion: deals now stall between Demo and Proposal")
fig.tight_layout(); fig.savefig(CH / "02_stage_conversion.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 4.6))
x = np.arange(len(src))
ax.bar(x - .2, src.demo_to_proposal * 100, .38, color=BLUE, label="Demo → Proposal")
ax.bar(x + .2, src.win_rate * 100, .38, color=GREEN, label="Win rate (created → won)")
for i, r in src.iterrows():
    ax.text(i - .2, r.demo_to_proposal * 100 + 1.2, f"{r.demo_to_proposal:.0%}", ha="center", fontsize=10)
    ax.text(i + .2, r.win_rate * 100 + 1.2, f"{r.win_rate:.0%}", ha="center", fontsize=10)
ax.set_xticks(x, [f"{s}\n{a:.0%} of 2024 deals → {b:.0%} of 2025" for s, a, b in zip(src.lead_source, src.share_2024, src.share_2025)], fontsize=9.5)
ax.set_ylabel("%"); ax.grid(axis="y", alpha=.6); ax.legend(frameon=False)
ax.set_title(f"Outbound deals convert at about half the rate of inbound, and became {src.set_index('lead_source').share_2025['Outbound']:.0%} of new deals")
fig.tight_layout(); fig.savefig(CH / "03_lead_source.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 4.6))
bands = ["0-10%", "10-20%", "20%+"]
for i, (b, col) in enumerate(zip(bands, [GREEN, ORANGE, RED])):
    v = [db[(db.segment == s) & (db.discount_band == b)].win_rate.squeeze() if len(db[(db.segment == s) & (db.discount_band == b)]) else np.nan for s in SEGS]
    n = [db[(db.segment == s) & (db.discount_band == b)].deals.squeeze() if len(db[(db.segment == s) & (db.discount_band == b)]) else 0 for s in SEGS]
    ax.bar(np.arange(3) + (i - 1) * .27, np.array(v, dtype=float) * 100, .27, color=col, label=f"Discount {b}")
    for j, (vv, nn) in enumerate(zip(v, n)):
        if not np.isnan(vv):
            ax.text(j + (i - 1) * .27, vv * 100 + 1.5, f"{vv:.0%}\nn={nn}", ha="center", fontsize=8.5)
ax.set_xticks(range(3), SEGS); ax.set_ylabel("Win rate after reaching Negotiation"); ax.set_ylim(0, 110); ax.grid(axis="y", alpha=.6); ax.legend(frameon=False, ncol=3)
ax.set_title("Deeper discounts do not win more deals")
fig.tight_layout(); fig.savefig(CH / "04_discount_win_rate.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 4.6))
ax.bar(slp.slips, slp.win_rate * 100, color=[GREEN, ORANGE, RED], width=.55)
for i, r in slp.iterrows():
    ax.text(i, r.win_rate * 100 + 1.5, f"{r.win_rate:.0%}  ({r.deals} deals)", ha="center")
ax.set_xlabel("Times the close date was pushed out"); ax.set_ylabel("Win rate (deals that reached Proposal)"); ax.set_ylim(0, 100); ax.grid(axis="y", alpha=.6)
ax.set_title("A deal that slips twice almost never closes")
fig.tight_layout(); fig.savefig(CH / "05_slips_win_rate.png", dpi=150); plt.close(fig)

f1 = fb[fb.week == 1].sort_values("bias")
fig, ax = plt.subplots(figsize=(12, 5.2))
ax.barh(f1.rep_name, f1.bias * 100, color=[RED if b > .15 else (ORANGE if b < -.10 else "#525252") for b in f1.bias])
for i, b in enumerate(f1.bias):
    ax.text(b * 100 + (1 if b >= 0 else -1), i, f"{b:+.0%}", va="center", ha="left" if b >= 0 else "right", fontsize=10)
ax.axvline(0, color=MUT, lw=1); ax.set_xlabel("Week-1 commit vs actual bookings, 2024-2025 (%)"); ax.grid(axis="x", alpha=.6)
_o, _u = f1[f1.bias > .15], f1[f1.bias < -.10]
ax.set_title(f"{len(_o)} reps over-commit by {_o.bias.min():.0%}-{_o.bias.max():.0%}; {len(_u)} under-commit")
fig.tight_layout(); fig.savefig(CH / "06_forecast_bias.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 4.6))
labels = ["Quota", "Open pipeline", "CRM-weighted\n(stage probability)", "Expected\n(2025 win rates)"]
vals = [cov["quota_usd"], cov["pipeline_usd"], cov["crm_weighted_usd"], cov["expected_usd"]]
ax.bar(labels, np.array(vals) / 1e6, color=["#404040", BLUE, PURPLE, ORANGE], width=.55)
for i, v in enumerate(vals):
    ax.text(i, v / 1e6 + .05, M(v) + ("" if i == 0 else f"\n{v / cov['quota_usd']:.0%} of quota"), ha="center", fontsize=10)
ax.set_ylabel("$M"); ax.grid(axis="y", alpha=.6); ax.set_ylim(0, max(vals) / 1e6 * 1.2)
ax.set_title(f"Q1 2026: {cov['coverage']:.1f}x pipeline coverage, but only {cov['expected_vs_quota']:.0%} of quota expected to close")
fig.tight_layout(); fig.savefig(CH / "07_q1_2026_pipeline.png", dpi=150); plt.close(fig)

# ======================================================================= findings
P = lambda v: f"{v:.1%}"
y4, y5 = yr.loc[2024], yr.loc[2025]
f24, f25 = fun[fun.created_year == 2024].set_index("from_stage"), fun[fun.created_year == 2025].set_index("from_stage")
S = src.set_index("lead_source")
mm = dis[(dis.segment == "Mid-Market")].set_index("created_year")
QE = qe.set_index("is_quarter_end_close")
D = db.set_index(["segment", "discount_band"])
SL = slp.set_index("slips")
F1 = fb[fb.week == 1].set_index("rep_name")
over = F1[F1.bias > .15].sort_values("bias", ascending=False)
under = F1[F1.bias < -.10].sort_values("bias")
CV = cvb.set_index("band")
f = f"""# Findings: Cobalt Route sales pipeline and forecast (simulated data)

All numbers are produced by `python/03_analysis.py` from `data/clean/`. Bookings are after discount, in USD.

## 1. The team stopped hitting the number in 2025
- Quota attainment fell from **{P(y4.attainment)}** in 2024 to **{P(y5.attainment)}** in 2025: bookings grew {y5.bookings_usd / y4.bookings_usd - 1:.0%} ({M(y4.bookings_usd)} → {M(y5.bookings_usd)}) while quota grew {y5.quota_usd / y4.quota_usd - 1:.0%}.
- The 2025 plan assumed more pipeline would mean more bookings. Deals created rose **{y5.deals_created / y4.deals_created - 1:.0%}** ({int(y4.deals_created):,} → {int(y5.deals_created):,}) and deals won {y5.deals_won / y4.deals_won - 1:.0%}, but the average won deal fell {1 - y5.avg_deal_usd / y4.avg_deal_usd:.0%} ({M(y4.avg_deal_usd)} → {M(y5.avg_deal_usd)}), so bookings grew far less than quota.
- The reported 2025 win rate ({P(y5.win_rate)}) flatters the team: {int(y5.stale_deals)} deals with 2025 close dates were never closed out. Counting them as lost, it is **{P(y5.win_rate_incl_stale)}**.
- Q2 and Q3 2025 closed at {P(qt.set_index('quarter').attainment['2025 Q2'])} and {P(qt.set_index('quarter').attainment['2025 Q3'])} of quota. Reps at or above quota in a quarter: {P(y4.reps_at_quota)} in 2024, {P(y5.reps_at_quota)} in 2025.

## 2. Where deals stall
| Stage step | 2024 deals | 2025 deals |
|---|---|---|
""" + "\n".join(f"| {s} → {f24.to_stage[s]} | {P(f24.conversion[s])} | {P(f25.conversion[s])} |" for s in STAGES) + f"""

- The biggest drop is **Demo → Proposal**: {P(f24.conversion['Demo'])} → {P(f25.conversion['Demo'])}. (2025 deals still open are not counted yet, so the later 2025 steps are an early read.)
- **Outbound** deals reach Proposal after a demo {P(S.demo_to_proposal['Outbound'])} of the time vs {P(S.demo_to_proposal['Inbound'])} for inbound, and win {P(S.win_rate['Outbound'])} vs {P(S.win_rate['Inbound'])}. Outbound went from {S.share_2024['Outbound']:.0%} to {S.share_2025['Outbound']:.0%} of new deals in 2025 (new SDR push), so the pipeline grew in the weakest source.
- **Mid-Market proposals take longer:** median days in Proposal {mm.loc[2024, 'Proposal']:.1f} → {mm.loc[2025, 'Proposal']:.1f} (procurement reviews).

## 3. Discounts do not buy wins
| Segment | Win rate at 0-10% | 10-20% | 20%+ |
|---|---|---|---|
""" + "\n".join(f"| {s} | {P(D.win_rate[(s, '0-10%')])} (n={D.deals[(s, '0-10%')]}) | {P(D.win_rate[(s, '10-20%')])} (n={D.deals[(s, '10-20%')]}) | {P(D.win_rate[(s, '20%+')])} (n={D.deals[(s, '20%+')]}) |" for s in SEGS) + f"""

- Win rate after reaching Negotiation, deals created 2024-2025. In SMB and Mid-Market, deals with 20%+ discount won **less** often; Enterprise samples are small.
- **End-of-quarter discounting:** deals closed in the last two weeks of a quarter carried an average discount of {P(QE.avg_discount[1])} vs {P(QE.avg_discount[0])} the rest of the quarter.
- In 2025, won deals gave away **{M(given_away)}** of list price in discount above 15%.

## 4. The forecast is biased, and slipped deals inflate it
- Team week-1 commit vs actual bookings: {team_fc.bias[1]:+.1%}; by week 7: {team_fc.bias[7]:+.1%}.
- Over-committers: """ + ", ".join(f"{n} {b:+.0%}" for n, b in over.bias.items()) + "; under-committers: " + ", ".join(f"{n} {b:+.0%}" for n, b in under.bias.items()) + f""".
- Win rate of deals that reached Proposal, by times the close date was pushed: 0 → **{P(SL.win_rate['0'])}**, 1 → {P(SL.win_rate['1'])}, 2 or more → **{P(SL.win_rate['2 or more'])}**.

## 5. Q1 2026 pipeline looks healthy until you weight it honestly
- Open pipeline closing in Q1 2026: **{M(cov['pipeline_usd'])}**, {cov['coverage']:.1f}x the {M(cov['quota_usd'])} quota.
- Weighted by CRM stage probability: {M(cov['crm_weighted_usd'])} ({P(cov['crm_weighted_coverage'])} of quota). Weighted by the **win rates 2025 deals actually achieved from each stage**: **{M(cov['expected_usd'])} ({P(cov['expected_vs_quota'])} of quota)**, a gap of {M(cov['gap_usd'])}.
- {M(cov['slipped_twice_usd'])} of the Q1 pipeline is in deals that have already slipped twice or more.
- A further **{cov['stale_deals']} stale deals ({M(cov['stale_usd'])})** are still open with close dates in the past: {cov['stale_usd'] / cov['open_usd_incl_stale']:.0%} of all open pipeline value. They are excluded above.
- History says coverage matters: rep-quarters that started under 2x coverage averaged {P(CV.avg_attainment['under 2x'])} attainment; 3x and above averaged {P(CV.avg_attainment['3x+'])}.

## What to do
1. **Add a qualification gate before Demo** for outbound deals (budget, timeline, decision maker confirmed) so AE time goes to deals that can reach Proposal.
2. **Close out stale deals** ({cov['stale_deals']} deals, {M(cov['stale_usd'])}) and make "close date in the past" an automatic task for the owner.
3. **Forecast rule:** deals that have slipped twice move out of Commit until the buyer confirms a date. Review the three over-committers' commits weekly.
4. **Discount approval above 15%** by the sales manager, with no extra end-of-quarter allowance: deeper discounts are not winning more deals ({M(given_away)} given away above 15% in 2025).
5. **Plan Q1 2026 on expected bookings, not CRM stage probability:** close a {M(cov['gap_usd'])} gap with more qualified pipeline now, mainly in """ + ", ".join(cr[cr.expected_vs_quota < cr.expected_vs_quota.max()].index[:2]) + """.
"""
(ROOT / "outputs" / "findings.md").write_text(f)
print(f)
