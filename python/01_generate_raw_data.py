"""
01_generate_raw_data.py
-----------------------
Generates SIMULATED Salesforce exports for Cobalt Route, a fictional B2B software
company that sells route-planning and ordering software (annual contracts) to
food, beverage and industrial distributors in North America and EMEA.

Built to behave like real CRM exports:
  * 12 account executives in 3 segments (SMB, Mid-Market, Enterprise), quarterly quotas
  * opportunities moving through 5 stages to Closed Won / Closed Lost, with full stage history
  * close dates that slip, reps who discount more than others, end-of-quarter discounting
  * a 2025 shift to outbound prospecting (more pipeline, lower quality)
  * stale "zombie" deals never closed out, weekly forecast submissions per rep
  * 12 kinds of data-quality problems found in real Salesforce exports (see README)

Run:  python 01_generate_raw_data.py      Output: ../data/raw/*.csv
"""
from pathlib import Path
import string
import numpy as np
import pandas as pd

SEED = 7
rng = np.random.default_rng(SEED)
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
START, END = pd.Timestamp("2023-07-01"), pd.Timestamp("2025-12-31")   # pipeline history from mid-2023; END = date of the export
STAGES = ["Prospecting", "Discovery", "Demo", "Proposal", "Negotiation"]
PROB = {"Prospecting": 10, "Discovery": 20, "Demo": 40, "Proposal": 60, "Negotiation": 80, "Closed Won": 100, "Closed Lost": 0}
FCAT = {"Prospecting": "Pipeline", "Discovery": "Pipeline", "Demo": "Pipeline", "Proposal": "Best Case", "Negotiation": "Commit",
        "Closed Won": "Closed", "Closed Lost": "Omitted"}


def sfid(prefix, n):
    """Salesforce-style 18-character ids"""
    chars = np.array(list(string.ascii_letters + string.digits))
    return [prefix + "5g00000" + "".join(rng.choice(chars, 8)) for _ in range(n)]


# =========================================================================== reps
REPS = [  # name, segment, region, skill, discount bias, forecast bias, activity, hire date
    ("Maya Collins", "SMB", "North America", 1.10, 0.00, 1.05, 1.05, "2022-03-01"),
    ("Daniel Okafor", "SMB", "North America", 0.95, 0.10, 1.40, 1.15, "2022-09-01"),
    ("Priya Raman", "SMB", "North America", 1.05, 0.00, 1.00, 0.95, "2023-01-15"),
    ("Lukas Weber", "SMB", "EMEA", 1.00, 0.00, 0.85, 1.00, "2022-06-01"),
    ("Sofia Marin", "SMB", "EMEA", 0.90, 0.00, 1.10, 0.90, "2023-05-01"),
    ("James Porter", "Mid-Market", "North America", 1.12, 0.00, 1.00, 1.00, "2021-11-01"),
    ("Hannah Brooks", "Mid-Market", "North America", 0.92, 0.10, 1.15, 1.10, "2022-02-01"),
    ("Omar Haddad", "Mid-Market", "EMEA", 1.02, 0.00, 0.80, 0.95, "2022-08-01"),
    ("Clara Jensen", "Mid-Market", "EMEA", 0.95, 0.00, 1.05, 0.80, "2025-04-01"),   # new hire, ramping
    ("Ethan Walsh", "Enterprise", "North America", 1.08, 0.00, 1.05, 1.00, "2020-06-01"),
    ("Grace Liu", "Enterprise", "North America", 0.95, 0.00, 1.20, 1.00, "2021-04-01"),
    ("Marco Rossi", "Enterprise", "EMEA", 1.00, 0.05, 0.95, 0.95, "2021-09-01"),
]
reps = pd.DataFrame(REPS, columns=["name", "segment", "region", "skill", "disc_bias", "fc_bias", "activity", "hire"])
reps["hire"] = pd.to_datetime(reps.hire)
reps["user_id"] = sfid("005", len(reps))
SEG = {  # opps per rep per month, list ACV median, sigma, stage medians (days), base discount
    "SMB": dict(rate=17, acv=11000, sig=.45, dur=[5, 7, 8, 10, 8], disc=.08, emp=(20, 150)),
    "Mid-Market": dict(rate=9, acv=34000, sig=.45, dur=[8, 12, 14, 18, 12], disc=.12, emp=(150, 1000)),
    "Enterprise": dict(rate=4.5, acv=120000, sig=.50, dur=[12, 18, 22, 30, 22], disc=.15, emp=(1000, 8000)),
}
BASE_ADV = [0.72, 0.66, 0.62, 0.70, 0.74]     # P->D, D->Demo, Demo->Prop, Prop->Neg, Neg->Won
SRC_MOD = {"Inbound": [1, 1, 1, 1, 1], "Outbound": [.85, .95, .70, .95, 1], "Partner": [1.08, 1.05, 1.08, 1.05, 1.05], "Event": [1, 1, .90, 1, 1]}
SRC_MIX = {2023: ([.45, .30, .15, .10]), 2024: ([.45, .30, .15, .10]), 2025: ([.35, .45, .12, .08])}
SRCS = ["Inbound", "Outbound", "Partner", "Event"]
LOSS = ["No decision", "Price", "Competitor", "Timing", "Lost contact", "Missing feature"]

# =========================================================================== accounts
w1 = ["North", "Blue", "Prime", "Delta", "Summit", "Harbor", "Metro", "Coastal", "Valley", "Union", "Atlas", "Pioneer", "Granite", "Maple",
      "Redwood", "Silver", "Lakeside", "Highland", "Eastgate", "Westfield", "Keystone", "Sterling", "Bridge", "Crown", "Golden", "Riverbend"]
w2 = ["Foods", "Distribution", "Supply", "Logistics", "Wholesale", "Beverages", "Provisions", "Trading", "Fresh", "Dairy", "Industrial", "Brands"]
suf = {"North America": ["Inc.", "LLC", "Co."], "EMEA": ["Ltd", "GmbH", "S.A.", "B.V."]}
IND = ["Food & Beverage Distribution", "Foodservice Distribution", "Industrial Supplies", "Consumer Goods Distribution", "Pharma Distribution"]
acc_rows, used = [], set()
for seg in SEG:
    for region in ["North America", "EMEA"]:
        n = {"SMB": 700, "Mid-Market": 320, "Enterprise": 110}[seg] // (1 if region == "North America" else 2) + 40
        k = 0
        while k < n:
            nm = f"{rng.choice(w1)} {rng.choice(w2)}"
            if nm in used:
                nm = f"{rng.choice(w1)} {nm}"
            if nm in used:
                continue
            used.add(nm)
            lo, hi = SEG[seg]["emp"]
            acc_rows.append(dict(name=f"{nm} {rng.choice(suf[region])}", segment=seg, region=region, industry=rng.choice(IND),
                                 employees=int(rng.integers(lo, hi)), country=rng.choice(["United States", "Canada"] if region == "North America"
                                                                                          else ["United Kingdom", "Germany", "Netherlands", "Spain", "France"])))
            k += 1
acc = pd.DataFrame(acc_rows)


def _fix_repeat(name, taken):
    """'Atlas Atlas Fresh Ltd' -> 'Granite Atlas Fresh Ltd' (no random draw, so the rest of the data is unchanged)"""
    w = name.split()
    if w[0] != w[1]:
        return name
    k = w1.index(w[0])
    for step in range(1, len(w1)):
        cand = [w1[(k + step) % len(w1)]] + w[1:]
        if " ".join(cand[:-1]) not in taken:          # compare without the legal suffix
            return " ".join(cand)
    return name


_taken = set(acc.name.str.rsplit(" ", n=1).str[0])
for i, nm0 in acc.name.items():
    nm1 = _fix_repeat(nm0, _taken)
    if nm1 != nm0:
        _taken.add(nm1.rsplit(" ", 1)[0])
        acc.loc[i, "name"] = nm1
acc["account_id"] = sfid("001", len(acc))
acc["created"] = START - pd.to_timedelta(rng.integers(30, 900, len(acc)), unit="D")
won_accounts = set()

# =========================================================================== opportunities
opps, hist = [], []
months = pd.period_range("2023-07", "2025-12", freq="M")


def q_end(d):
    return (d.to_period("Q").end_time).normalize()


for r in reps.itertuples():
    sp = SEG[r.segment]
    pool = acc[(acc.segment == r.segment) & (acc.region == r.region)]
    for p in months:
        if p.start_time < r.hire:
            continue
        ramp = min(1.0, 0.45 + 0.2 * ((p.start_time - r.hire).days // 30))
        boost = 1.25 if p.year == 2025 else 1.0                     # 2025: new outbound SDR push
        n = rng.poisson(sp["rate"] * r.activity * ramp * boost)
        for _ in range(n):
            created = p.start_time + pd.Timedelta(days=int(rng.integers(0, p.days_in_month)))
            src = rng.choice(SRCS, p=SRC_MIX[p.year])
            a = pool.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
            expansion = a.account_id in won_accounts and rng.random() < .55
            lst = float(np.round(rng.lognormal(np.log(sp["acv"] * (.5 if expansion else 1)), sp["sig"]), -2))
            dur = [rng.lognormal(np.log(d * (26 / 18 if (r.segment == "Mid-Market" and i == 3 and p.year == 2025) else 1)), .5) for i, d in enumerate(sp["dur"])]
            # walk the stages
            reached, outcome = 0, None
            for i in range(5):
                adv = BASE_ADV[i] * SRC_MOD[src][i]
                if i >= 3:
                    adv *= r.skill
                if expansion:
                    adv = min(.95, adv * 1.12)
                if i == 4 and r.segment == "Enterprise":
                    adv *= .95
                if rng.random() < min(adv, .97):
                    reached = i + 1
                else:
                    outcome = "Closed Lost"
                    break
            if outcome is None:
                outcome = "Closed Won"
            last_stage = min(reached, 4)                                # index of the last open stage entered
            # stage entry dates
            t, entered = created, []
            for i in range(last_stage + 1):
                entered.append(t)
                t = t + pd.Timedelta(days=float(dur[i] * (1 if i < last_stage or outcome == "Closed Won" else rng.uniform(.6, 1.6))))
            # slipping close dates: lost deals that got far slip more
            slips = rng.poisson(.35 if outcome == "Closed Won" else (1.4 if last_stage >= 3 else .3))
            close = t + pd.Timedelta(days=int(slips * rng.integers(18, 32)))
            # discount (set at proposal), end-of-quarter pressure
            disc = 0.0
            if last_stage >= 3:
                qe_bump = .06 if (q_end(close) - close).days <= 14 else 0
                disc = float(np.clip(sp["disc"] + r.disc_bias + qe_bump + rng.normal(0, .03), 0, .40))
                if outcome == "Closed Won" and disc > .20 and rng.random() < .02:   # discount barely changes the outcome
                    outcome = "Closed Lost"
            amount = round(lst * (1 - disc), 2)
            # expected close date set at creation (end of month of the typical cycle), moved on each slip
            exp_close = (created + pd.Timedelta(days=sum(sp["dur"]))).to_period("M").end_time.normalize()
            oid = len(opps)
            stale = outcome == "Closed Lost" and pd.Timestamp("2025-01-01") <= created < pd.Timestamp("2025-10-01") and rng.random() < .12
            # history rows: stage entries
            cd = exp_close
            rows = []
            for i, d in enumerate(entered):
                rows.append([oid, d, STAGES[i], (lst if i < 3 else amount), cd])
            # slip rows
            for s in range(slips):
                sd = entered[-1] + (close - entered[-1]) * (s + 1) / (slips + 1)
                cd = max(cd, sd.normalize()).to_period("M").end_time.normalize() + pd.offsets.MonthEnd(1)
                rows.append([oid, sd, STAGES[last_stage], amount if last_stage >= 3 else lst, cd])
            if not stale:
                rows.append([oid, close, outcome, amount if outcome == "Closed Won" else (amount if last_stage >= 3 else lst), close.normalize()])
            rows = [x for x in rows if x[1] <= END]                    # export date cut-off
            status = "open" if (stale or close > END) else outcome
            if status == "open" and not stale and rows[-1][4] < END:   # live deal: the rep has already moved its close date forward
                rows.append([oid, END - pd.Timedelta(days=int(rng.integers(1, 20))), rows[-1][2], rows[-1][3],
                             max(close, END + pd.Timedelta(days=1)).to_period("M").end_time.normalize()])
            hist += rows
            cur_stage = rows[-1][2]
            cur_close = rows[-1][4]
            if outcome == "Closed Won" and close <= END:
                won_accounts.add(a.account_id)
            opps.append(dict(oid=oid, account_id=a.account_id, owner=r.user_id, rep=r.name, segment=r.segment, region=r.region,
                             type="Expansion" if expansion else "New Business", source=src, created=created, close=close if status != "open" else cur_close,
                             stage=cur_stage if status == "open" else outcome, list_amount=lst, discount=disc, amount=amount,
                             loss_reason=rng.choice(LOSS) if status == "Closed Lost" else "", stale=stale, acc_name=a["name"]))
op = pd.DataFrame(opps)
H = pd.DataFrame(hist, columns=["oid", "ts", "stage", "amount", "close_date"])

# =========================================================================== quotas: calibrated so 2024 lands near target and 2025 misses
op["close_q"] = pd.PeriodIndex(op.close, freq="Q")
won = op[op.stage == "Closed Won"]
bk = won.groupby(["segment", won.close.dt.year]).amount.sum() / won.groupby(["segment", won.close.dt.year]).owner.nunique() / 4
q_rows = []
for r in reps.itertuples():
    base = bk[(r.segment, 2024)] / 1.0
    for q in pd.period_range("2024Q1", "2026Q1", freq="Q"):
        if q.end_time < r.hire:
            continue
        mult = {2024: 1.0, 2025: 1.30, 2026: 1.43}[q.year]   # 2025 plan assumed the new outbound pipeline would convert; 2026 +10%
        ramp = min(1.0, 0.5 + 0.25 * ((q.start_time - r.hire).days // 90)) if q.start_time >= r.hire else 0.5
        q_rows.append(dict(rep=r.name, owner=r.user_id, q=q, quota=round(base * mult * r.activity ** .5 * ramp, -3)))
quota = pd.DataFrame(q_rows)

# =========================================================================== forecast submissions (week 1 and week 7 of each quarter)
fc = []
act = won.groupby(["owner", "close_q"]).amount.sum()
for r in reps.itertuples():
    for q in pd.period_range("2024Q1", "2025Q4", freq="Q"):
        if q.end_time < r.hire:
            continue
        a = act.get((r.user_id, q), 0.0)
        for wk, k in [(1, 1.0), (7, .4)]:
            commit = a * (1 + (r.fc_bias - 1) * k) * rng.normal(1, .12 if wk == 1 else .06)
            fc.append(dict(OwnerId=r.user_id, Fiscal_Quarter=f"{q.year} Q{q.quarter}", Week_of_Quarter=wk,
                           Commit_Amount=round(max(commit, 0), -2), Best_Case_Amount=round(max(commit, 0) * rng.uniform(1.25, 1.45), -2)))
fcs = pd.DataFrame(fc)

# =========================================================================== write raw exports WITH data-quality problems
op["Id"] = sfid("006", len(op))
H["OpportunityId"] = H.oid.map(op.set_index("oid").Id)
RATE = {2024: 1.08, 2025: 1.10, 2026: 1.10}

# 1) duplicate account records typed differently
dups = acc.sample(80, random_state=SEED).copy()
dups["name"] = dups.name.map(lambda s: rng.choice([s.upper(), s.replace(" Inc.", ", Inc").replace(" Ltd", " Limited"), s.rstrip(".") + " ", s.replace(" ", "  ", 1)]))
dups["new_id"] = sfid("001", len(dups))
dmap = dict(zip(dups.account_id, dups.new_id))
moved = op.account_id.isin(dmap) & (rng.random(len(op)) < .5)
op.loc[moved, "account_id"] = op.loc[moved, "account_id"].map(dmap)
acc_out = pd.concat([acc, dups.drop(columns="account_id").rename(columns={"new_id": "account_id"})], ignore_index=True)
acc_out.rename(columns={"account_id": "Id", "name": "Name", "industry": "Industry", "employees": "NumberOfEmployees", "country": "BillingCountry",
                        "segment": "Segment__c", "region": "Region__c", "created": "CreatedDate"})[
    ["Id", "Name", "Industry", "NumberOfEmployees", "BillingCountry", "Segment__c", "Region__c", "CreatedDate"]] \
    .assign(CreatedDate=lambda d: pd.to_datetime(d.CreatedDate).dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")).to_csv(RAW / "sf_accounts.csv", index=False)

# 2) EUR deals: half of EMEA opportunities are booked in EUR
eur = (op.region == "EMEA") & (rng.random(len(op)) < .5)
yr = op.close.dt.year.clip(upper=2026)
op["CurrencyIsoCode"] = np.where(eur, "EUR", "USD")
op["Amount"] = np.where(eur, (op.amount / yr.map(RATE)).round(2), op.amount)
op["List_Amount__c"] = np.where(eur, (op.list_amount / yr.map(RATE)).round(2), op.list_amount)
# 3) stage picklist changed in mid-2024: old labels for closed deals
old = (op.close < "2024-07-01")   # deals closed before the picklist change
op["StageName"] = op.stage
op.loc[old & (op.stage == "Closed Won"), "StageName"] = rng.choice(["Won", "Closed-Won"], (old & (op.stage == "Closed Won")).sum())
op.loc[old & (op.stage == "Closed Lost"), "StageName"] = "Lost"
# 4) discount typed as a whole number on the old field (2024 H1)
op["Discount__c"] = np.where(old & (op.discount > 0), (op.discount * 100).round(1), op.discount.round(4))
# 5) early-stage open deals often have no amount
open_early = op.stage.isin(["Prospecting", "Discovery"]) & (rng.random(len(op)) < .35)
op.loc[open_early, ["Amount", "List_Amount__c"]] = np.nan
# 6) closed won deals with a blank close date (integration bug)
blank_cd = op[op.stage == "Closed Won"].sample(9, random_state=SEED).index
op["CloseDate"] = op.close.dt.strftime("%d/%m/%Y")
op.loc[blank_cd, "CloseDate"] = ""
op["CreatedDate"] = (op.created + pd.to_timedelta(rng.integers(8 * 3600, 18 * 3600, len(op)), unit="s")).dt.strftime("%d/%m/%Y %H:%M")
op["IsClosed"] = op.stage.isin(["Closed Won", "Closed Lost"])
op["IsWon"] = op.stage == "Closed Won"
op["Probability"] = op.stage.map(PROB)
op["ForecastCategoryName"] = op.stage.map(FCAT)
op["Name"] = op.acc_name + " - " + op.type
# 7) test opportunities created by admins
test = pd.DataFrame(dict(Id=sfid("006", 25), Name=[f"TEST - do not use {i}" for i in range(25)], AccountId=acc.account_id.iloc[0],
                         OwnerId=reps.user_id.iloc[0], Type="New Business", LeadSource="Inbound",
                         CreatedDate=pd.Series(pd.date_range("2024-02-01", periods=25, freq="23D")).dt.strftime("%d/%m/%Y 09:00"),
                         CloseDate=pd.Series(pd.date_range("2024-02-10", periods=25, freq="23D")).dt.strftime("%d/%m/%Y"),
                         StageName="Closed Won", Amount=1.0, List_Amount__c=1.0, Discount__c=0.0, CurrencyIsoCode="USD", Probability=100,
                         ForecastCategoryName="Closed", IsClosed=True, IsWon=True, Loss_Reason__c=""))
cols = ["Id", "Name", "AccountId", "OwnerId", "Type", "LeadSource", "CreatedDate", "CloseDate", "StageName", "Amount", "List_Amount__c",
        "Discount__c", "CurrencyIsoCode", "Probability", "ForecastCategoryName", "IsClosed", "IsWon", "Loss_Reason__c"]
op_out = op.rename(columns={"account_id": "AccountId", "owner": "OwnerId", "type": "Type", "source": "LeadSource", "loss_reason": "Loss_Reason__c"})
pd.concat([op_out[cols], test[cols]], ignore_index=True).to_csv(RAW / "sf_opportunities.csv", index=False)

# 8) opportunity history, with part of it exported twice; amounts in the deal currency
H = H.merge(op[["oid", "CurrencyIsoCode"]], on="oid")
H["Amount"] = np.where(H.CurrencyIsoCode == "EUR", (H.amount / H.close_date.dt.year.clip(upper=2026).map(RATE)).round(2), H.amount)
H["StageName"] = H.stage
H["Probability"] = H.stage.map(PROB)
H["ForecastCategory"] = H.stage.map(FCAT)
H["CreatedDate"] = H.ts.dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
H["CloseDate"] = H.close_date.dt.strftime("%Y-%m-%d")
H = H.sort_values(["ts", "OpportunityId"]).reset_index(drop=True)
H["Id"] = sfid("008", len(H))
Hout = H[["Id", "OpportunityId", "CreatedDate", "StageName", "Amount", "CloseDate", "ForecastCategory", "Probability"]]
Hout = pd.concat([Hout, Hout.sample(frac=.02, random_state=SEED)], ignore_index=True)
Hout.to_csv(RAW / "sf_opportunity_history.csv", index=False)

# 9) users export
reps.assign(Title="Account Executive", IsActive=True).rename(columns={"user_id": "Id", "name": "Name", "segment": "Segment__c", "region": "Region__c",
                                                                      "hire": "HireDate"})[["Id", "Name", "Title", "Segment__c", "Region__c", "IsActive", "HireDate"]] \
    .assign(HireDate=lambda d: d.HireDate.dt.strftime("%Y-%m-%d")).to_csv(RAW / "sf_users.csv", index=False)
# 10) quota sheet kept by finance: quarter typed three different ways, rep by name
fmt = [lambda q: f"Q{q.quarter}-{q.year}", lambda q: f"{q.year} Q{q.quarter}", lambda q: f"{q.year}-Q{q.quarter}"]
quota["Quarter"] = [fmt[i % 3](q) for i, q in enumerate(quota.q)]
quota.rename(columns={"rep": "Rep Name", "quota": "Quota (USD)"})[["Rep Name", "Quarter", "Quota (USD)"]].to_csv(RAW / "finance_quotas.csv", index=False)
# 11) forecast submissions
fcs.to_csv(RAW / "sf_forecast_submissions.csv", index=False)
# 12) currency table
pd.DataFrame(dict(Year=[2024, 2025, 2026], EUR_USD=[1.08, 1.10, 1.10])).to_csv(RAW / "currency_rates.csv", index=False)

print(f"opportunities {len(op):,} (+25 test)  history rows {len(Hout):,}  accounts {len(acc_out):,}")
print(op.stage.value_counts().to_string())
for f in sorted(RAW.glob("*.csv")):
    print(f"  {f.name:30s} {sum(1 for _ in open(f)) - 1:>8,} rows")
