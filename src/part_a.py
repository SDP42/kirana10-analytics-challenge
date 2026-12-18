"""Part A: reproduce all ten answer-sheet numbers from the raw files.

Run:  python src/clean.py && python src/part_a.py
Writes outputs/tables/part_a_answers.csv and prints the answer sheet.
"""
import pandas as pd
import numpy as np

import config as C
from clean import load_clean

T = load_clean()
D = T["delivered"]          # clean delivered orders, rupees, IST, with CM
CUST = T["customers"]
SESS = T["sessions"]
MKT = T["marketing"]

answers = []


def ans(q, label, value):
    answers.append((q, label, value))


# ---------------------------------------------------------------- A1
a1 = D[(D.order_date >= "2026-04-01") & (D.order_date <= "2026-11-30")]
ans("A1", "Clean delivered orders", f"{len(a1):,}")

# ---------------------------------------------------------------- A2
oct_ = D[D.order_month == "2026-10"]
ans("A2", "Oct 2026 net revenue (Rs)", f"{oct_.net_revenue.sum():,.0f}")

# ---------------------------------------------------------------- A3
cm = D.groupby("order_month").cm.mean()
ans("A3", "CM/order Sep 2026 (Rs)", f"{cm['2026-09']:.2f}")
ans("A3", "CM/order Nov 2026 (Rs)", f"{cm['2026-11']:.2f}")


# ---------------------------------------------------------------- A4 / A5
def first_and_next(delivered: pd.DataFrame) -> pd.DataFrame:
    """For each customer: first delivered order, its late flag, and hours to the next one."""
    x = delivered.sort_values(["customer_id", "order_ts_ist", "order_id"])
    x = x.assign(rank=x.groupby("customer_id").cumcount())
    first = x[x["rank"] == 0].set_index("customer_id")[["order_ts_ist", "late"]]
    second = x[x["rank"] == 1].set_index("customer_id")["order_ts_ist"].rename("next_ts")
    f = first.join(second)
    f["hours_to_next"] = (f.next_ts - f.order_ts_ist).dt.total_seconds() / 3600
    f["repeat30"] = f.hours_to_next <= 720
    return f


new_cust = CUST[(~CUST.is_qa) & (CUST.signup_ts_ist >= "2026-04-01")].customer_id
FN = first_and_next(D[D.customer_id.isin(new_cust)])
FN["first_month"] = FN.order_ts_ist.dt.to_period("M").astype(str)

jul = FN[FN.first_month == "2026-07"]
ans("A4", "July cohort size", f"{len(jul):,}")
ans("A4", "July cohort 30-day repeat %", f"{jul.repeat30.mean() * 100:.2f}")

a5 = FN[(FN.order_ts_ist >= "2026-04-01") & (FN.order_ts_ist < "2026-09-01")]
rep = a5.groupby("late").repeat30.mean() * 100
ans("A5", "30-day repeat % (late first order)", f"{rep[True]:.2f}")
ans("A5", "30-day repeat % (on-time first order)", f"{rep[False]:.2f}")

# ---------------------------------------------------------------- A6
nov = D[D.order_month == "2026-11"]
late_nov = nov.groupby("store_id").late.mean().sort_values(ascending=False)
worst = late_nov.index[0]
wk = D[D.store_id == worst].groupby("order_week").late.mean()
first_wk = wk[wk > 0.25].index.min()
ans("A6", "Store with highest Nov late share", f"{worst} ({late_nov.iloc[0] * 100:.1f}%)")
ans("A6", "First week late share > 25% (Monday)", first_wk.strftime("%Y-%m-%d"))

# ---------------------------------------------------------------- A7
# Riders: refund rate on their deliveries is a >8 sd outlier (27-29% vs ~3%).
D_ = D.assign(has_ref=D.refund_amt > 0)
rider_rate = D_.groupby("rider_id").has_ref.mean()
z = (rider_rate - rider_rate.median()) / rider_rate.std()
ring_riders = sorted(rider_rate[z > 5].index)
# Accounts: customers with near-total refunds (refund > 45% of basket) on orders
# delivered by those riders; every one of them sits on one of 9 shared phones.
abuse = D_[D_.rider_id.isin(ring_riders) & (D_.refund_amt / D_.gmv > 0.45)]
seed_accts = abuse.customer_id.unique()
ring_devices = CUST[CUST.customer_id.isin(seed_accts)].device_id.unique()
ring_accts = CUST[CUST.device_id.isin(ring_devices)].customer_id
assert set(ring_accts) == set(seed_accts), "device and refund definitions disagree"
ring_refunds = T["refunds"].merge(T["orders_all"][["order_id", "customer_id"]], on="order_id")
ring_total = ring_refunds[ring_refunds.customer_id.isin(ring_accts)].amount_inr.sum()
ans("A7", "Rider IDs", ", ".join(ring_riders))
ans("A7", "Customer accounts in group", f"{len(ring_accts)}")
ans("A7", "Total refunded to group (Rs)", f"{ring_total:,.0f}")

# ---------------------------------------------------------------- A8
s = SESS[(SESS.date_ist >= "2026-09-01") & (SESS.date_ist <= "2026-11-30")]
tot = s.groupby("app_version")[["sessions", "orders_placed"]].sum()
conv = tot.orders_placed / tot.sessions * 100
city = s.groupby(["city", "app_version"])[["sessions", "orders_placed"]].sum().unstack()
city_conv = city["orders_placed"] / city["sessions"] * 100
city_diff = (city_conv["5.0"] - city_conv["4.9"]).dropna()
w = city["sessions"]["5.0"].loc[city_diff.index]
wdiff = (city_diff * w).sum() / w.sum()
ans("A8", "Conversion % v4.9", f"{conv['4.9']:.3f}")
ans("A8", "Conversion % v5.0", f"{conv['5.0']:.3f}")
ans("A8", "Within-city diff (pp, 5.0-4.9, weighted by 5.0 sessions)", f"{wdiff:+.3f}")
ans("A8", "Verdict", "better" if wdiff > 0 else "worse")

# ---------------------------------------------------------------- A9
fest = D[D.coupon_code == "FEST50"]
pre_oct = D[D.order_ts_ist < "2026-10-01"].customer_id.unique()
fest_exist = fest.customer_id.isin(pre_oct)
existing = fest[fest_exist].customer_id.unique()
ex_orders = D[D.customer_id.isin(existing)]
aug_sep = ex_orders[ex_orders.order_month.isin(["2026-08", "2026-09"])].gmv.mean()
oct_nov = ex_orders[ex_orders.order_month.isin(["2026-10", "2026-11"])].gmv.mean()
ans("A9", "% FEST50 orders by existing customers", f"{fest_exist.mean() * 100:.2f}")
ans("A9", "Existing users avg gmv Aug-Sep (Rs)", f"{aug_sep:.2f}")
ans("A9", "Existing users avg gmv Oct-Nov (Rs)", f"{oct_nov:.2f}")

# ---------------------------------------------------------------- A10
paid = ["google_ads", "meta_ads", "referral", "influencer"]
spend = MKT[MKT.date_ist.dt.to_period("M") == "2026-10"].groupby("channel").spend_inr.sum()
signups = CUST[(~CUST.is_qa) & (CUST.signup_month == "2026-10")].acquisition_channel.value_counts()
cac = (spend[paid] / signups[paid]).sort_values()
for ch in paid:
    ans("A10", f"CAC {ch} (Rs)", f"{cac[ch]:.2f}")
ans("A10", "Cheapest channel", cac.index[0])
ans("A10", "Most expensive channel", cac.index[-1])

# ---------------------------------------------------------------- output
out = pd.DataFrame(answers, columns=["question", "item", "answer"])
C.TABLES_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(C.TABLES_DIR / "part_a_answers.csv", index=False)
print(out.to_string(index=False))
