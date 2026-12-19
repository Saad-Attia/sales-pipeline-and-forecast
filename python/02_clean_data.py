"""
02_clean_data.py
----------------
Cleans the Salesforce and finance exports into a star schema, logs every fix with
its row count (data/clean/data_quality_log.csv) and builds the derived tables:
stage history with days in stage, and the pipeline snapshot at the start of each quarter.

Run:  python 02_clean_data.py      Output: ../data/clean/*.csv
"""
from pathlib import Path
import re
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)
EXPORT = pd.Timestamp("2025-12-31")
STAGES = ["Prospecting", "Discovery", "Demo", "Proposal", "Negotiation", "Closed Won"]
ORDER = {s: i + 1 for i, s in enumerate(STAGES)}
PROB = {"Prospecting": .10, "Discovery": .20, "Demo": .40, "Proposal": .60, "Negotiation": .80}
log = []


def note(issue, source, rows, action, impact=""):
    log.append(dict(step=len(log) + 1, issue=issue, source_file=source, rows_affected=int(rows), action=action, impact=impact))
    print(f"[{len(log):02d}] {issue}: {rows:,}")


op = pd.read_csv(RAW / "sf_opportunities.csv", dtype={"Loss_Reason__c": str}, keep_default_na=True)
raw_n = len(op)
acc = pd.read_csv(RAW / "sf_accounts.csv")
users = pd.read_csv(RAW / "sf_users.csv")
hist = pd.read_csv(RAW / "sf_opportunity_history.csv")
rates = pd.read_csv(RAW / "currency_rates.csv").set_index("Year").EUR_USD

# =========================================================================== dates exported in UK format
op["created_date"] = pd.to_datetime(op.CreatedDate, format="%d/%m/%Y %H:%M").dt.normalize()
op["close_date"] = pd.to_datetime(op.CloseDate, format="%d/%m/%Y")
note("Opportunity report exported with UK dates (DD/MM/YYYY)", "sf_opportunities.csv", len(op),
     "Parsed with an explicit day-first format", "Guessing would swap day and month for every date with day <= 12")

# =========================================================================== test opportunities
test = op.Name.str.startswith("TEST")
note("Admin test opportunities ('TEST - do not use')", "sf_opportunities.csv", test.sum(), "Removed", "25 fake Closed Won deals at $1")
op = op[~test].copy()

# =========================================================================== stage picklist change
STAGE_MAP = {"Won": "Closed Won", "Closed-Won": "Closed Won", "Lost": "Closed Lost"}
chg = op.StageName.isin(STAGE_MAP)
note("Old stage labels from before the July 2024 picklist change ('Won', 'Closed-Won', 'Lost')", "sf_opportunities.csv", chg.sum(),
     "Mapped to 'Closed Won' / 'Closed Lost'", "Win rates in H1 2024 would otherwise be missing those deals")
op["stage"] = op.StageName.replace(STAGE_MAP)

# =========================================================================== discount stored as a whole number
big = op.Discount__c > 1
note("Discount typed as a whole number on the old field (15 instead of 0.15)", "sf_opportunities.csv", big.sum(),
     "Divided by 100 where the value is above 1", "Those deals would show 15x the real discount")
op["discount_pct"] = np.where(big, op.Discount__c / 100, op.Discount__c).round(4)

# =========================================================================== hist: duplicates, dates
hdup = hist.duplicated(["OpportunityId", "CreatedDate", "StageName", "CloseDate", "Amount"])
note("Opportunity history rows exported twice", "sf_opportunity_history.csv", hdup.sum(), "Removed exact duplicates",
     "Stage counts and days in stage would be inflated")
hist = hist[~hdup].copy()
hist["ts"] = pd.to_datetime(hist.CreatedDate, format="%Y-%m-%dT%H:%M:%S.000Z")
hist["hist_close"] = pd.to_datetime(hist.CloseDate)
hist = hist[hist.OpportunityId.isin(op.Id)].sort_values(["OpportunityId", "ts"]).reset_index(drop=True)

# =========================================================================== closed won with no close date
blank = op.close_date.isna() & (op.stage == "Closed Won")
won_dt = hist[hist.StageName == "Closed Won"].groupby("OpportunityId").ts.max().dt.normalize()
op.loc[blank, "close_date"] = op.loc[blank, "Id"].map(won_dt)
note("Closed Won deals with a blank close date (integration bug)", "sf_opportunities.csv", blank.sum(),
     "Filled with the date the deal was moved to Closed Won in the history", "Their bookings would fall out of every quarter")
assert op.close_date.notna().all()

# =========================================================================== currency
eur = op.CurrencyIsoCode == "EUR"
yr = op.close_date.dt.year.clip(upper=2026)
for c_in, c_out in [("Amount", "amount_usd"), ("List_Amount__c", "list_amount_usd")]:
    op[c_out] = np.where(eur, op[c_in] * yr.map(rates), op[c_in]).round(2)
note("EMEA deals booked in EUR", "sf_opportunities.csv", eur.sum(),
     "Converted to USD at the yearly finance rate of the close year (currency_rates.csv: 1.08 in 2024, 1.10 in 2025)",
     "Mixing currencies would understate EMEA bookings by about 9%")
h_cur = hist.OpportunityId.map(op.set_index("Id").CurrencyIsoCode)
hist["amount_usd"] = np.where(h_cur == "EUR", hist.Amount * hist.hist_close.dt.year.clip(upper=2026).map(rates), hist.Amount).round(2)

# =========================================================================== missing amounts
na = op.amount_usd.isna()
note("Early-stage open deals with no amount entered", "sf_opportunities.csv", na.sum(),
     "Kept as blank; counted in deal counts, excluded from pipeline value (no amount was guessed)", "All are in Prospecting or Discovery")

# =========================================================================== duplicate accounts
acc["key"] = (acc.Name.str.lower().str.replace(r"[.,]", "", regex=True).str.replace(r"\b(inc|llc|co|ltd|limited|gmbh|sa|s a|bv|b v)\b", "", regex=True)
              .str.replace(r"\s+", " ", regex=True).str.strip() + "|" + acc.Region__c)
acc["created"] = pd.to_datetime(acc.CreatedDate, format="%Y-%m-%dT%H:%M:%S.000Z")
acc = acc.sort_values(["key", "created", "Id"])
master = acc.groupby("key").Id.transform("first")
amap = dict(zip(acc.Id, master))
moved = (op.AccountId.map(amap) != op.AccountId).sum()
note("Duplicate account records (same company typed differently: case, 'Inc.' vs ', Inc', extra spaces)", "sf_accounts.csv",
     (acc.Id != master).sum(), f"Matched on a cleaned name + region, kept the oldest record, re-pointed {moved} opportunities",
     "Account counts and expansion analysis would double-count these companies")
op["account_id"] = op.AccountId.map(amap)
accounts = acc[acc.Id == master].copy()

# =========================================================================== stale pipeline
op["status"] = np.where(op.stage == "Closed Won", "Won", np.where(op.stage == "Closed Lost", "Lost", "Open"))
op["is_stale"] = ((op.status == "Open") & (op.close_date < EXPORT)).astype(int)
note("Stale open deals: still open but the close date has already passed", "sf_opportunities.csv", op.is_stale.sum(),
     "Flagged is_stale = 1 and excluded from pipeline coverage (not deleted)",
     f"${op.loc[op.is_stale == 1, 'amount_usd'].sum():,.0f} of pipeline that nobody is working")

# =========================================================================== quotas
q = pd.read_csv(RAW / "finance_quotas.csv")


def parse_q(s):
    m = re.search(r"(\d{4}).*?Q([1-4])|Q([1-4]).*?(\d{4})", s)
    y, n = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
    return pd.Period(f"{y}Q{n}", freq="Q")


q["q"] = q.Quarter.map(parse_q)
q["rep_id"] = q["Rep Name"].map(users.set_index("Name").Id)
assert q.rep_id.notna().all()
note("Quota sheet writes quarters three ways ('Q1-2024', '2024 Q2', '2024-Q3') and names reps instead of ids", "finance_quotas.csv", len(q),
     "Parsed every label to a quarter; matched rep names to Salesforce user ids", f"All {q.rep_id.notna().sum()} rows matched")

# =========================================================================== stage history: first entry into each stage
st = hist[hist.StageName.isin(STAGES + ["Closed Lost"])].copy()
first = st.drop_duplicates(["OpportunityId", "StageName"], keep="first")[["OpportunityId", "StageName", "ts"]]
first = first.sort_values(["OpportunityId", "ts"])
first["exited"] = first.groupby("OpportunityId").ts.shift(-1)
first = first[first.StageName.isin(STAGES[:-1])].copy()           # days are measured in the 5 open stages
first["is_current"] = first.exited.isna().astype(int)
first["exited"] = first.exited.fillna(EXPORT + pd.Timedelta(days=1))
first["days_in_stage"] = ((first.exited - first.ts).dt.total_seconds() / 86400).round(1)
first["stage_order"] = first.StageName.map(ORDER)
reach = first.groupby("OpportunityId").stage_order.max()
op["highest_stage_order"] = op.Id.map(reach)
op.loc[op.status == "Won", "highest_stage_order"] = 6
assert op.highest_stage_order.notna().all()

# =========================================================================== slips: close date moved later while the deal was open
ho = hist[~hist.StageName.isin(["Closed Won", "Closed Lost"])].copy()
ho["prev"] = ho.groupby("OpportunityId").hist_close.shift()
ho["slip"] = (ho.hist_close > ho.prev).astype(int)
op["slip_count"] = op.Id.map(ho.groupby("OpportunityId").slip.sum()).fillna(0).astype(int)

# =========================================================================== derived columns
op["cycle_days"] = np.where(op.status != "Open", (op.close_date - op.created_date).dt.days, np.nan)
qe = op.close_date.dt.to_period("Q").dt.end_time.dt.normalize()
op["is_quarter_end_close"] = ((op.status != "Open") & ((qe - op.close_date).dt.days <= 13)).astype(int)
op["discount_band"] = np.where(op.highest_stage_order >= 4,
                               pd.cut(op.discount_pct, [-.001, .10, .20, 1], labels=["0-10%", "10-20%", "20%+"]).astype(str), "No proposal")
op["weighted_amount_usd"] = np.where(op.status == "Open", op.amount_usd * op.stage.map(PROB), np.nan).round(2)
op["created_year"] = op.created_date.dt.year
op["slip_band"] = op.slip_count.clip(upper=2).map({0: "0", 1: "1", 2: "2 or more"})
op["close_quarter"] = op.close_date.dt.to_period("Q").astype(str)
seg = users.set_index("Id")
op["segment"] = op.OwnerId.map(seg.Segment__c)
op["region"] = op.OwnerId.map(seg.Region__c)

# =========================================================================== pipeline snapshot at the start of each quarter
snap_rows = []
closed_at = hist[hist.StageName.isin(["Closed Won", "Closed Lost"])].groupby("OpportunityId").ts.min()
for qq in pd.period_range("2024Q1", "2026Q1", freq="Q"):
    t = qq.start_time
    h = hist[hist.ts < t]
    last = h.groupby("OpportunityId").tail(1).set_index("OpportunityId")
    is_open = ~last.index.map(lambda i: closed_at.get(i, pd.Timestamp.max) < t)
    last = last[is_open & ~last.StageName.isin(["Closed Won", "Closed Lost"])]
    last = last[(last.hist_close >= t) & (last.hist_close <= qq.end_time)]
    last = last.assign(rep_id=last.index.map(op.set_index("Id").OwnerId),
                       weighted=lambda d: d.amount_usd * d.StageName.map(PROB))
    g = last.groupby("rep_id").agg(pipeline_usd=("amount_usd", "sum"), weighted_usd=("weighted", "sum"), open_deals=("amount_usd", "size"))
    for rid, r in g.iterrows():
        snap_rows.append(dict(quarter_start=t, rep_id=rid, pipeline_usd=round(r.pipeline_usd, 2), weighted_usd=round(r.weighted_usd, 2), open_deals=int(r.open_deals)))
snap = pd.DataFrame(snap_rows)

# =========================================================================== write the star schema
dates = pd.DataFrame({"date": pd.date_range("2023-07-01", "2026-12-31")})
dates["year"] = dates.date.dt.year
dates["quarter"] = "Q" + dates.date.dt.quarter.astype(str)
dates["year_quarter"] = dates.date.dt.year.astype(str) + " " + dates.quarter
dates["quarter_start"] = dates.date.dt.to_period("Q").dt.start_time
dates["month_no"] = dates.date.dt.month
dates["month_name"] = dates.date.dt.strftime("%b")
dates["month_start"] = dates.date.dt.to_period("M").dt.start_time
dates["week_of_quarter"] = ((dates.date - dates.quarter_start).dt.days // 7 + 1)

dim_rep = users.rename(columns={"Id": "rep_id", "Name": "rep_name", "Segment__c": "segment", "Region__c": "region", "HireDate": "hire_date"})[
    ["rep_id", "rep_name", "segment", "region", "hire_date"]]
dim_rep["segment_order"] = dim_rep.segment.map({"SMB": 1, "Mid-Market": 2, "Enterprise": 3})
dim_stage = pd.DataFrame(dict(stage=STAGES + ["Closed Lost"], stage_order=[1, 2, 3, 4, 5, 6, 7],
                              probability=[.10, .20, .40, .60, .80, 1.0, 0.0],
                              forecast_category=["Pipeline", "Pipeline", "Pipeline", "Best Case", "Commit", "Closed", "Omitted"]))
dim_account = accounts.rename(columns={"Id": "account_id", "Name": "account_name", "Industry": "industry", "NumberOfEmployees": "employees",
                                       "BillingCountry": "country", "Segment__c": "segment", "Region__c": "region"})[
    ["account_id", "account_name", "industry", "employees", "country", "segment", "region"]]
fo = op.rename(columns={"Id": "opp_id", "OwnerId": "rep_id", "Type": "type", "LeadSource": "lead_source", "stage": "current_stage",
                        "Loss_Reason__c": "loss_reason"})[
    ["opp_id", "account_id", "rep_id", "segment", "region", "type", "lead_source", "created_date", "close_date", "status", "is_stale",
     "current_stage", "highest_stage_order", "list_amount_usd", "amount_usd", "discount_pct", "discount_band", "weighted_amount_usd",
     "cycle_days", "slip_count", "slip_band", "is_quarter_end_close", "created_year", "close_quarter", "loss_reason", "CurrencyIsoCode"]].rename(
    columns={"CurrencyIsoCode": "original_currency"})
fsh = first.rename(columns={"OpportunityId": "opp_id", "StageName": "stage", "ts": "entered_date", "exited": "exited_date"})
fsh["rep_id"] = fsh.opp_id.map(op.set_index("Id").OwnerId)
fsh["created_year"] = fsh.opp_id.map(op.set_index("Id").created_year)
fsh = fsh[["opp_id", "rep_id", "stage", "stage_order", "entered_date", "exited_date", "days_in_stage", "is_current", "created_year"]]
fq = q.assign(quarter_start=q.q.dt.start_time)[["rep_id", "quarter_start", "Quota (USD)"]].rename(columns={"Quota (USD)": "quota_usd"})
fc = pd.read_csv(RAW / "sf_forecast_submissions.csv")
fc["quarter_start"] = fc.Fiscal_Quarter.map(lambda s: pd.Period(s.replace(" ", ""), freq="Q").start_time)
ffc = fc.rename(columns={"OwnerId": "rep_id", "Week_of_Quarter": "week", "Commit_Amount": "commit_usd", "Best_Case_Amount": "best_case_usd"})[
    ["rep_id", "quarter_start", "week", "commit_usd", "best_case_usd"]]

out = {"dim_date": dates, "dim_rep": dim_rep, "dim_stage": dim_stage, "dim_account": dim_account, "fact_opportunities": fo,
       "fact_stage_history": fsh, "fact_quota": fq, "fact_forecast": ffc, "fact_pipeline_snapshot": snap}
for name, df in out.items():
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    df.to_csv(CLEAN / f"{name}.csv", index=False)
    print(f"  {name:24s} {len(df):>7,} rows")

assert fo.opp_id.is_unique and len(fo) == raw_n - test.sum()
note("Opportunity reconciliation", "sf_opportunities.csv", len(fo),
     f"{raw_n:,} raw - {test.sum()} test = {len(fo):,} clean opportunities; {(fo.status == 'Won').sum()} won, {(fo.status == 'Lost').sum()} lost, "
     f"{(fo.status == 'Open').sum()} open; won bookings ${fo.loc[fo.status == 'Won', 'amount_usd'].sum():,.2f}", "Balances exactly")
pd.DataFrame(log).to_csv(CLEAN / "data_quality_log.csv", index=False)
print(f"\n{len(log)} log entries")
