"""
04_build_sheets.py
------------------
Builds sheets/Pipeline_Forecast_Workbook.xlsx: a working spreadsheet for Google Sheets
(also opens in Excel). The data tabs hold the clean opportunities, quotas and forecasts;
every analysis tab is formulas on those tabs (SUMIFS, COUNTIFS, INDEX/MATCH, IFERROR),
which work the same way in Google Sheets and Excel. No macros, no Excel-only functions.

Open in Google Sheets: Google Drive > New > File upload, then right-click the file >
Open with > Google Sheets, then File > Save as Google Sheets.

Run after 03_analysis.py:  python 04_build_sheets.py
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L

ROOT = Path(__file__).resolve().parents[1]
CLEAN, TAB, OUT = ROOT / "data" / "clean", ROOT / "outputs" / "tables", ROOT / "sheets"
OUT.mkdir(exist_ok=True)
F = "Arial"
H = Font(name=F, bold=True, color="FFFFFF")
HF = PatternFill("solid", fgColor="1F2937")
INP = Font(name=F, color="0000FF")
CAL = Font(name=F, color="000000")
GRN = Font(name=F, color="008000")
B = Font(name=F, bold=True)
YEL = PatternFill("solid", fgColor="FFFF00")
USD, PCT, INT, X = '$#,##0;($#,##0);-', '0.0%;(0.0%);-', '#,##0;(#,##0);-', '0.0"x"'

o = pd.read_csv(CLEAN / "fact_opportunities.csv", parse_dates=["created_date", "close_date"])
reps = pd.read_csv(CLEAN / "dim_rep.csv")
q = pd.read_csv(CLEAN / "fact_quota.csv", parse_dates=["quarter_start"])
fc = pd.read_csv(CLEAN / "fact_forecast.csv", parse_dates=["quarter_start"])
NAME = reps.set_index("rep_id").rep_name
SEGMAP = reps.set_index("rep_id").segment
qlabel = lambda d: f"{d.year}Q{(d.month - 1) // 3 + 1}"
wb = Workbook()


def header(ws, row, cols, col0=1):
    for i, h in enumerate(cols):
        c = ws.cell(row=row, column=col0 + i, value=h)
        c.font, c.fill, c.alignment = H, HF, Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 30


def title(ws, t, sub):
    ws["A1"], ws["A2"] = t, sub
    ws["A1"].font = Font(name=F, bold=True, size=14)
    ws["A2"].font = Font(name=F, italic=True, color="6B7280")


def widths(ws, w):
    for i, v in enumerate(w, 1):
        ws.column_dimensions[L(i)].width = v


def put(ws, r, c, v, font=CAL, fmt=None, fill=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    return cell


# ================================================================= README
ws = wb.active
ws.title = "README"
lines = [
    ("Cobalt Route - Sales Pipeline & Forecast Workbook", Font(name=F, bold=True, size=16)),
    ("SIMULATED DATA. Cobalt Route is a fictional B2B software company. Built from data/clean by python/04_build_sheets.py.", Font(name=F, italic=True, color="B91C1C")),
    ("", None),
    ("Open in Google Sheets", B),
    ("Google Drive > New > File upload > choose this file. Right-click it > Open with > Google Sheets, then File > Save as Google Sheets.", CAL),
    ("Every formula uses functions that work in both Google Sheets and Excel (SUMIFS, COUNTIFS, INDEX, MATCH, IFERROR).", CAL),
    ("", None),
    ("Colours", B),
    ("Black = formulas. Blue = numbers typed in (inputs). Yellow = cells you can change (filters on Funnel, win-rate overrides on Q1_2026_Forecast).", CAL),
    ("", None),
    ("Tabs", B),
    ("Opportunities, Quota, Forecast: the clean data (one row per opportunity / rep-quarter / forecast submission).", CAL),
    ("Attainment: bookings, quota and attainment by rep and quarter (SUMIFS on the data tabs).", CAL),
    ("Funnel: stage-to-stage conversion with dropdown filters for created year, segment and lead source.", CAL),
    ("Discounts: win rate by discount band within each segment, and the end-of-quarter discount gap.", CAL),
    ("Forecast_Accuracy: week-1 and week-7 commit against actual bookings for each rep.", CAL),
    ("Q1_2026_Forecast: every open deal closing in Q1 2026, valued three ways: as entered, CRM stage probability, and the win rates 2025 deals actually achieved.", CAL),
    ("Data_Quality_Log: every cleaning fix, with row counts.", CAL),
    ("", None),
    ("Definitions", B),
    ("Bookings = amount after discount (USD) of Closed Won deals, by close date. Attainment = bookings / quota.", CAL),
    ("Win rate = won / (won + lost); open and stale deals are not counted. Stage conversion = of closed deals that reached a stage, the share that reached the next one.", CAL),
    ("Stale deal = still open but its close date has already passed. Slip = close date moved later while the deal was open.", CAL),
    ("Pipeline coverage = open pipeline with a close date in the quarter / the quarter's quota.", CAL),
]
for i, (t, f) in enumerate(lines, 1):
    put(ws, i, 1, t, f or CAL)
ws.column_dimensions["A"].width = 150

# ================================================================= data tabs
ws = wb.create_sheet("Opportunities")
cols = ["opp_id", "rep_name", "segment", "region", "lead_source", "type", "created_date", "created_year", "close_date", "close_year", "close_quarter",
        "status", "is_stale", "current_stage", "highest_stage_order", "amount_usd", "list_amount_usd", "discount_pct", "discount_band", "slip_count",
        "is_quarter_end_close"]
d = o.assign(rep_name=o.rep_id.map(NAME), close_year=o.close_date.dt.year, close_quarter=o.close_date.map(qlabel))[cols]
header(ws, 1, cols)
for r, row in enumerate(d.itertuples(index=False), start=2):
    for c, v in enumerate(row, start=1):
        if isinstance(v, pd.Timestamp):
            v = v.to_pydatetime()
        elif pd.isna(v):
            v = None
        cell = ws.cell(row=r, column=c, value=v)
        cell.font = CAL
    ws.cell(row=r, column=7).number_format = "yyyy-mm-dd"
    ws.cell(row=r, column=9).number_format = "yyyy-mm-dd"
    ws.cell(row=r, column=16).number_format = USD
    ws.cell(row=r, column=17).number_format = USD
    ws.cell(row=r, column=18).number_format = PCT
NO = len(d) + 1
ws.freeze_panes = "B2"
ws.auto_filter.ref = f"A1:{L(len(cols))}{NO}"
widths(ws, [22, 16, 12, 14, 11, 13, 12, 10, 12, 10, 11, 8, 8, 13, 10, 12, 12, 10, 12, 9, 10])
C = {c: f"Opportunities!${L(i + 1)}$2:${L(i + 1)}${NO}" for i, c in enumerate(cols)}

ws = wb.create_sheet("Quota")
header(ws, 1, ["rep_name", "segment", "quarter", "quota_usd"])
qq = q.assign(rep_name=q.rep_id.map(NAME), segment=q.rep_id.map(SEGMAP), quarter=q.quarter_start.map(qlabel))
for r, row in enumerate(qq[["rep_name", "segment", "quarter", "quota_usd"]].itertuples(index=False), start=2):
    for c, v in enumerate(row, start=1):
        put(ws, r, c, v, INP if c == 4 else CAL, USD if c == 4 else None)
NQ = len(qq) + 1
widths(ws, [16, 12, 10, 12])
QC = {k: f"Quota!${L(i + 1)}$2:${L(i + 1)}${NQ}" for i, k in enumerate(["rep_name", "segment", "quarter", "quota_usd"])}

ws = wb.create_sheet("Forecast")
header(ws, 1, ["rep_name", "quarter", "week", "commit_usd", "best_case_usd"])
ff = fc.assign(rep_name=fc.rep_id.map(NAME), quarter=fc.quarter_start.map(qlabel))
for r, row in enumerate(ff[["rep_name", "quarter", "week", "commit_usd", "best_case_usd"]].itertuples(index=False), start=2):
    for c, v in enumerate(row, start=1):
        put(ws, r, c, v, INP if c >= 4 else CAL, USD if c >= 4 else None)
NF = len(ff) + 1
widths(ws, [16, 10, 7, 13, 13])
FC = {k: f"Forecast!${L(i + 1)}$2:${L(i + 1)}${NF}" for i, k in enumerate(["rep_name", "quarter", "week", "commit_usd", "best_case_usd"])}

# ================================================================= Attainment
ws = wb.create_sheet("Attainment", 1)
title(ws, "Quota attainment by rep and quarter", "Bookings = SUMIFS on Opportunities (status Won, close quarter); quota from the Quota tab")
QS = [f"{y}Q{n}" for y in (2024, 2025) for n in range(1, 5)]
rep_order = reps.sort_values(["segment_order", "rep_name"])
blocks = [("Bookings (USD)", 4), ("Quota (USD)", 4 + len(rep_order) + 4), ("Attainment", 4 + 2 * (len(rep_order) + 4))]
for name, r0 in blocks:
    put(ws, r0 - 1, 1, name, B)
    header(ws, r0, ["Rep", "Segment"] + QS + ["2024", "2025"])
    for i, rp in enumerate(rep_order.itertuples(), start=1):
        r = r0 + i
        put(ws, r, 1, rp.rep_name)
        put(ws, r, 2, rp.segment)
        for j, ql in enumerate(QS, start=3):
            colq = f"{L(j)}${r0}"
            if name.startswith("Bookings"):
                f = f'=SUMIFS({C["amount_usd"]},{C["rep_name"]},$A{r},{C["status"]},"Won",{C["close_quarter"]},{colq})'
                put(ws, r, j, f, CAL, USD)
            elif name.startswith("Quota"):
                f = f'=SUMIFS({QC["quota_usd"]},{QC["rep_name"]},$A{r},{QC["quarter"]},{colq})'
                put(ws, r, j, f, GRN, USD)
            else:
                rb, rq = blocks[0][1] + i, blocks[1][1] + i
                put(ws, r, j, f'=IFERROR({L(j)}{rb}/{L(j)}{rq},"")', CAL, PCT)
        for j, y in [(11, 0), (12, 1)]:
            a, b = L(3 + 4 * y), L(6 + 4 * y)
            if name.startswith("Attainment"):
                rb, rq = blocks[0][1] + i, blocks[1][1] + i
                put(ws, r, j, f'=IFERROR({L(j)}{rb}/{L(j)}{rq},"")', B, PCT)
            else:
                put(ws, r, j, f"=SUM({a}{r}:{b}{r})", B, USD)
    rt = r0 + len(rep_order) + 1
    put(ws, rt, 1, "Team", B)
    for j in range(3, 13):
        if name.startswith("Attainment"):
            put(ws, rt, j, f'=IFERROR({L(j)}{blocks[0][1] + len(rep_order) + 1}/{L(j)}{blocks[1][1] + len(rep_order) + 1},"")', B, PCT)
        else:
            put(ws, rt, j, f"=SUM({L(j)}{r0 + 1}:{L(j)}{r0 + len(rep_order)})", B, USD)
ar0 = blocks[2][1]
ws.conditional_formatting.add(f"C{ar0 + 1}:L{ar0 + len(rep_order) + 1}",
                              ColorScaleRule(start_type="num", start_value=0.5, start_color="F87171", mid_type="num", mid_value=1, mid_color="FFFFFF",
                                             end_type="num", end_value=1.5, end_color="4ADE80"))
widths(ws, [16, 12] + [12] * 10)
ws.freeze_panes = "C4"

# ================================================================= Funnel (with dropdown filters)
ws = wb.create_sheet("Funnel", 2)
title(ws, "Stage conversion (closed deals)", "Change the yellow cells. Conversion = share of deals that reached a stage and moved to the next one")
for r, (lab, val, opts) in enumerate([("Created year", 2025, "2024,2025"), ("Segment", "All", "All,SMB,Mid-Market,Enterprise"),
                                      ("Lead source", "All", "All,Inbound,Outbound,Partner,Event")], start=4):
    put(ws, r, 1, lab, B)
    put(ws, r, 2, val, INP, fill=YEL)
    dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"B{r}")
crit = (f'{C["created_year"]},$B$4,{C["segment"]},IF($B$5="All","*",$B$5),{C["lead_source"]},IF($B$6="All","*",$B$6),{C["status"]},"<>Open"')
header(ws, 8, ["Stage", "Order", "Deals that reached it", "Moved to next stage", "Conversion", "Same step, 2024 deals (all)"])
STG = ["Prospecting", "Discovery", "Demo", "Proposal", "Negotiation", "Closed Won"]
for i, s in enumerate(STG[:-1], start=1):
    r = 8 + i
    put(ws, r, 1, f"{s} → {STG[i]}")
    put(ws, r, 2, i, INP)
    put(ws, r, 3, f'=COUNTIFS({C["highest_stage_order"]},">="&B{r},{crit})', CAL, INT)
    put(ws, r, 4, f'=COUNTIFS({C["highest_stage_order"]},">="&(B{r}+1),{crit})', CAL, INT)
    put(ws, r, 5, f'=IFERROR(D{r}/C{r},"")', B, PCT)
    put(ws, r, 6, f'=IFERROR(COUNTIFS({C["highest_stage_order"]},">="&(B{r}+1),{C["created_year"]},2024,{C["status"]},"<>Open")/'
                  f'COUNTIFS({C["highest_stage_order"]},">="&B{r},{C["created_year"]},2024,{C["status"]},"<>Open"),"")', CAL, PCT)
put(ws, 14, 1, "Win rate, created → won", B)
put(ws, 14, 5, f'=IFERROR(COUNTIFS({C["highest_stage_order"]},">=1",{crit.replace(chr(34) + "<>Open" + chr(34), chr(34) + "Won" + chr(34))})/C9,"")', B, PCT)
widths(ws, [30, 8, 18, 18, 12, 22])

# ================================================================= Discounts
ws = wb.create_sheet("Discounts", 3)
title(ws, "Do discounts win deals?", "Win rate after reaching Negotiation, deals created 2024-2025, by discount band within each segment")
header(ws, 4, ["Segment", "0-10%", "10-20%", "20%+", "Deals 0-10%", "Deals 10-20%", "Deals 20%+"])
for i, s in enumerate(["SMB", "Mid-Market", "Enterprise"], start=5):
    put(ws, i, 1, s)
    for j, b in enumerate(["0-10%", "10-20%", "20%+"]):
        base = f'{C["segment"]},$A{i},{C["discount_band"]},"{b}",{C["highest_stage_order"]},">=5",{C["created_year"]},">=2024"'
        put(ws, i, 2 + j, f'=IFERROR(COUNTIFS({base},{C["status"]},"Won")/COUNTIFS({base},{C["status"]},"<>Open"),"")', CAL, PCT)
        put(ws, i, 5 + j, f'=COUNTIFS({base},{C["status"]},"<>Open")', CAL, INT)
ws.conditional_formatting.add("B5:D7", ColorScaleRule(start_type="num", start_value=0.5, start_color="F87171", end_type="num", end_value=0.9, end_color="4ADE80"))
put(ws, 10, 1, "End-of-quarter discounting (deals that reached Proposal, closed 2024-2025)", B)
header(ws, 11, ["Closed in", "Deals", "Avg discount", "Win rate"])
for i, (lab, flag) in enumerate([("Last 2 weeks of the quarter", 1), ("Rest of the quarter", 0)], start=12):
    base = f'{C["is_quarter_end_close"]},{flag},{C["highest_stage_order"]},">=4",{C["status"]},"<>Open",{C["close_year"]},">=2024",{C["close_year"]},"<=2025"'
    put(ws, i, 1, lab)
    put(ws, i, 2, f"=COUNTIFS({base})", CAL, INT)
    put(ws, i, 3, f"=IFERROR(AVERAGEIFS({C['discount_pct']},{base}),\"\")", CAL, PCT)
    put(ws, i, 4, f'=IFERROR(COUNTIFS({base.replace(chr(34) + "<>Open" + chr(34), chr(34) + "Won" + chr(34))})/B{i},"")', CAL, PCT)
widths(ws, [30, 12, 12, 12, 12, 12, 12])

# ================================================================= Forecast accuracy
ws = wb.create_sheet("Forecast_Accuracy", 4)
title(ws, "Forecast accuracy by rep, 2024-2025", "Bias = commit / actual bookings - 1. Positive = over-commits")
header(ws, 4, ["Rep", "Segment", "Bookings 2024-25", "Week-1 commit", "Week-1 bias", "Week-7 commit", "Week-7 bias"])
for i, rp in enumerate(rep_order.itertuples(), start=5):
    put(ws, i, 1, rp.rep_name)
    put(ws, i, 2, rp.segment)
    put(ws, i, 3, f'=SUMIFS({C["amount_usd"]},{C["rep_name"]},$A{i},{C["status"]},"Won",{C["close_year"]},">=2024",{C["close_year"]},"<=2025")', CAL, USD)
    put(ws, i, 4, f'=SUMIFS({FC["commit_usd"]},{FC["rep_name"]},$A{i},{FC["week"]},1)', GRN, USD)
    put(ws, i, 5, f'=IFERROR(D{i}/C{i}-1,"")', B, PCT)
    put(ws, i, 6, f'=SUMIFS({FC["commit_usd"]},{FC["rep_name"]},$A{i},{FC["week"]},7)', GRN, USD)
    put(ws, i, 7, f'=IFERROR(F{i}/C{i}-1,"")', CAL, PCT)
rt = 5 + len(rep_order)
put(ws, rt, 1, "Team", B)
for j in (3, 4, 6):
    put(ws, rt, j, f"=SUM({L(j)}5:{L(j)}{rt - 1})", B, USD)
put(ws, rt, 5, f'=IFERROR(D{rt}/C{rt}-1,"")', B, PCT)
put(ws, rt, 7, f'=IFERROR(F{rt}/C{rt}-1,"")', B, PCT)
ws.conditional_formatting.add(f"E5:E{rt - 1}", ColorScaleRule(start_type="num", start_value=-0.3, start_color="FB923C", mid_type="num", mid_value=0,
                                                             mid_color="FFFFFF", end_type="num", end_value=0.4, end_color="F87171"))
put(ws, rt + 2, 1, "Win rate by close-date slips (deals that reached Proposal, created 2024-2025)", B)
header(ws, rt + 3, ["Times the close date was pushed", "Deals", "Win rate"])
for k, (lab, crit_s) in enumerate([("0", '"0"'), ("1", '"1"'), ("2 or more", '">=2"')]):
    r = rt + 4 + k
    base = f'{C["slip_count"]},{crit_s},{C["highest_stage_order"]},">=4",{C["status"]},"<>Open",{C["created_year"]},">=2024"'
    put(ws, r, 1, lab)
    put(ws, r, 2, f"=COUNTIFS({base})", CAL, INT)
    put(ws, r, 3, f'=IFERROR(COUNTIFS({base.replace(chr(34) + "<>Open" + chr(34), chr(34) + "Won" + chr(34))})/B{r},"")', B, PCT)
widths(ws, [30, 12, 16, 14, 12, 14, 12])

# ================================================================= Q1 2026 forecast model
ws = wb.create_sheet("Q1_2026_Forecast", 5)
title(ws, "Q1 2026: what will the open pipeline really close?", "Live open deals (not stale) with a close date in Q1 2026. Win rates from 2025 deals; type an override in yellow to test a scenario")
# win-rate table (formulas on Opportunities, override column)
put(ws, 4, 1, "Win rate from each stage (2025 deals that are closed)", B)
header(ws, 5, ["Segment", "Stage", "Order", "CRM probability", "Win rate from stage (2025)", "Override", "Used"])
PR = {"Prospecting": .10, "Discovery": .20, "Demo": .40, "Proposal": .60, "Negotiation": .80}
r = 6
for s in ["SMB", "Mid-Market", "Enterprise"]:
    for k, st in enumerate(STG[:-1], start=1):
        put(ws, r, 1, s)
        put(ws, r, 2, st)
        put(ws, r, 3, k, INP)
        put(ws, r, 4, PR[st], INP, PCT)
        base = f'{C["segment"]},$A{r},{C["created_year"]},2025,{C["highest_stage_order"]},">="&$C{r}'
        put(ws, r, 5, f'=IFERROR(COUNTIFS({base},{C["status"]},"Won")/COUNTIFS({base},{C["status"]},"<>Open"),0)', CAL, PCT)
        put(ws, r, 6, None, INP, PCT, YEL)
        put(ws, r, 7, f'=IF(F{r}="",E{r},F{r})', B, PCT)
        ws.cell(row=r, column=8, value=f"=A{r}&\"|\"&B{r}").font = CAL
        r += 1
WR_END = r - 1
put(ws, 5, 8, "key", CAL)
# deal list
live = o[(o.status == "Open") & (o.is_stale == 0) & (o.close_date >= "2026-01-01") & (o.close_date <= "2026-03-31")].sort_values(["segment", "amount_usd"], ascending=[True, False])
top = WR_END + 3
put(ws, top - 1, 1, "Summary", B)
sumrow = top
labels = ["Quota Q1 2026", "Open pipeline", "Coverage", "CRM-weighted", "CRM-weighted vs quota", "Expected (win rates)", "Expected vs quota", "Gap to quota",
          "In deals slipped 2+ times"]
lst0 = top + len(labels) + 3
lst_end = lst0 + len(live)
for i, lab in enumerate(labels):
    put(ws, sumrow + i, 1, lab, B)
put(ws, sumrow, 2, f'=SUMIFS({QC["quota_usd"]},{QC["quarter"]},"2026Q1")', GRN, USD)
put(ws, sumrow + 1, 2, f"=SUM(F{lst0 + 1}:F{lst_end})", CAL, USD)
put(ws, sumrow + 2, 2, f"=IFERROR(B{sumrow + 1}/B{sumrow},\"\")", B, X)
put(ws, sumrow + 3, 2, f"=SUM(H{lst0 + 1}:H{lst_end})", CAL, USD)
put(ws, sumrow + 4, 2, f"=IFERROR(B{sumrow + 3}/B{sumrow},\"\")", CAL, PCT)
put(ws, sumrow + 5, 2, f"=SUM(J{lst0 + 1}:J{lst_end})", B, USD)
put(ws, sumrow + 6, 2, f"=IFERROR(B{sumrow + 5}/B{sumrow},\"\")", B, PCT)
put(ws, sumrow + 7, 2, f"=B{sumrow}-B{sumrow + 5}", B, USD)
put(ws, sumrow + 8, 2, f'=SUMIFS(F{lst0 + 1}:F{lst_end},G{lst0 + 1}:G{lst_end},">=2")', CAL, USD)
header(ws, lst0, ["Opportunity", "Rep", "Segment", "Current stage", "Close date", "Amount (USD)", "Slips", "CRM-weighted", "Win rate used", "Expected (USD)"])
for i, row in enumerate(live.itertuples(), start=lst0 + 1):
    put(ws, i, 1, row.opp_id)
    put(ws, i, 2, NAME[row.rep_id])
    put(ws, i, 3, row.segment)
    put(ws, i, 4, row.current_stage)
    put(ws, i, 5, row.close_date.to_pydatetime(), CAL, "yyyy-mm-dd")
    put(ws, i, 6, None if pd.isna(row.amount_usd) else float(row.amount_usd), INP, USD)
    put(ws, i, 7, int(row.slip_count), INP)
    put(ws, i, 8, f'=IFERROR(F{i}*INDEX($D$6:$D${WR_END},MATCH(C{i}&"|"&D{i},$H$6:$H${WR_END},0)),0)', CAL, USD)
    put(ws, i, 9, f'=IFERROR(INDEX($G$6:$G${WR_END},MATCH(C{i}&"|"&D{i},$H$6:$H${WR_END},0)),0)', CAL, PCT)
    put(ws, i, 10, f"=IFERROR(F{i}*I{i},0)", CAL, USD)
widths(ws, [26, 16, 12, 14, 16, 16, 9, 14, 13, 14])
ws.freeze_panes = "A6"

# ================================================================= data quality log
dq = pd.read_csv(CLEAN / "data_quality_log.csv")
ws = wb.create_sheet("Data_Quality_Log")
title(ws, "Data quality log", "Every fix made by python/02_clean_data.py")
header(ws, 4, list(dq.columns))
for i, row in enumerate(dq.itertuples(index=False), start=5):
    for j, v in enumerate(row, 1):
        c = put(ws, i, j, "" if (isinstance(v, float) and pd.isna(v)) else v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
widths(ws, [6, 50, 26, 12, 60, 50])

order = ["README", "Attainment", "Funnel", "Discounts", "Forecast_Accuracy", "Q1_2026_Forecast", "Opportunities", "Quota", "Forecast", "Data_Quality_Log"]
wb._sheets = [wb[n] for n in order]
wb.save(OUT / "Pipeline_Forecast_Workbook.xlsx")
print("saved", OUT / "Pipeline_Forecast_Workbook.xlsx", "| Q1 2026 deals:", len(live))
