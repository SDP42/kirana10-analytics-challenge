"""Part B: every number in the board report.

Run after clean.py.  Writes outputs/tables/*.csv and outputs/tables/metrics.json
(the single source the report and dashboard read from).
"""

import json

import numpy as np
import pandas as pd

import config as C
from clean import load_clean, load_raw, to_ist

T = load_clean()
D = T["delivered"]
O_ALL = T["orders_all"]  # de-duplicated, rupee-fixed, incl. test + cancelled
CUST = T["customers"]
STORES = T["stores"]
MKT = T["marketing"].assign(m=lambda x: x.date_ist.dt.to_period("M").astype(str))
SESS = T["sessions"]
REF = T["refunds"]

METRICS: dict = {}
TAB = C.TABLES_DIR
TAB.mkdir(parents=True, exist_ok=True)
MONTHS = [f"2026-{m:02d}" for m in range(4, 12)]
RING_RIDERS = ["RD1598", "RD6214", "RD8567", "RD9255"]


def save(df: pd.DataFrame, name: str):
    df.to_csv(TAB / f"{name}.csv")


# =================================================================== 0. ring flag
# (same rule as Part A A7: near-total refunds on ring-rider orders -> their 9 shared phones)
_seed = D[D.rider_id.isin(RING_RIDERS) & (D.refund_amt / D.gmv > 0.45)].customer_id.unique()
RING_DEVICES = CUST[CUST.customer_id.isin(_seed)].device_id.unique()
RING_ACCTS = set(CUST[CUST.device_id.isin(RING_DEVICES)].customer_id)
D["ring"] = D.customer_id.isin(RING_ACCTS)
D["fest"] = D.coupon_code.eq("FEST50")
D["b03"] = D.store_id.eq("B03")
D["noncod"] = D.payment_method.isin(C.GATEWAY_METHODS)

# =================================================================== 1. dashboard trust
raw = load_raw()["orders"]
raw["m"] = to_ist(raw.order_ts_utc).dt.to_period("M").astype(str)
pm = raw.store_id.isin(C.PAISE_STORES) & (to_ist(raw.order_ts_utc) >= pd.Timestamp(C.PAISE_FROM_IST))
raw_rupee = raw.copy()
raw_rupee.loc[pm, C.MONEY_COLS] /= 100
raw_rupee["is_test"] = raw_rupee.customer_id.str.startswith(C.QA_PREFIX) | (raw_rupee.store_id == C.LAB_STORE)

dedup = raw_rupee.drop_duplicates(subset=[c for c in raw.columns])
dup_rows = raw_rupee[raw_rupee.duplicated(subset=[c for c in raw.columns])]


def by_m(df, col="gmv"):
    return df.groupby("m")[col].sum().reindex(MONTHS).fillna(0)


rec = pd.DataFrame(
    {
        "dashboard_gmv": by_m(raw_rupee),  # matches CEO: 2.04 Cr Apr / 3.70 Cr Nov
        "less_duplicates": -by_m(dup_rows),
        "less_test_orders": -by_m(dedup[dedup.is_test]),
        "less_cancelled": -by_m(dedup[~dedup.is_test & (dedup.status == "cancelled")]),
    }
)
rec["clean_delivered_gmv"] = rec.sum(axis=1)
rec["check"] = D.groupby("order_month").gmv.sum().reindex(MONTHS)
assert np.allclose(rec.clean_delivered_gmv, rec.check), "reconciliation does not tie"
rec = rec.drop(columns="check")
rec["raw_unfixed_gmv"] = by_m(raw)  # what a naive sum of the file shows
rec["dashboard_orders"] = raw_rupee.groupby("m").size().reindex(MONTHS)
rec["clean_delivered_orders"] = D.groupby("order_month").size().reindex(MONTHS)
rec["discount"] = D.groupby("order_month").discount.sum().reindex(MONTHS)
rec["net_revenue"] = D.groupby("order_month").net_revenue.sum().reindex(MONTHS)
rec["total_cm"] = D.groupby("order_month").cm.sum().reindex(MONTHS)
rec["cm_per_order"] = D.groupby("order_month").cm.mean().reindex(MONTHS)
# same-store view: GMV from stores open before April
old_stores = STORES[STORES.open_date < "2026-04-01"].store_id
rec["gmv_stores_opened_2026"] = (
    D[~D.store_id.isin(old_stores)].groupby("order_month").gmv.sum().reindex(MONTHS).fillna(0)
)
save(rec, "dashboard_reconciliation")


def g(col: str, m: str) -> float:
    """One reconciliation cell as a float."""
    return float(rec.loc[m, col])


METRICS["dashboard"] = {
    "dash_gmv_apr": g("dashboard_gmv", "2026-04"),
    "dash_gmv_nov": g("dashboard_gmv", "2026-11"),
    "clean_gmv_apr": g("clean_delivered_gmv", "2026-04"),
    "clean_gmv_nov": g("clean_delivered_gmv", "2026-11"),
    "nov_gap": g("dashboard_gmv", "2026-11") - g("clean_delivered_gmv", "2026-11"),
    "nov_dup": -g("less_duplicates", "2026-11"),
    "nov_test": -g("less_test_orders", "2026-11"),
    "nov_cancel": -g("less_cancelled", "2026-11"),
    "total_gap_8m": float((rec.dashboard_gmv - rec.clean_delivered_gmv).sum()),
    "total_dup_8m": float(-rec.less_duplicates.sum()),
    "total_test_8m": float(-rec.less_test_orders.sum()),
    "total_cancel_8m": float(-rec.less_cancelled.sum()),
    "raw_unfixed_nov": g("raw_unfixed_gmv", "2026-11"),
    "paise_rows": int(
        (
            dedup.store_id.isin(C.PAISE_STORES)
            & (to_ist(dedup.order_ts_utc) >= pd.Timestamp(C.PAISE_FROM_IST))
        ).sum()
    ),
    "dash_growth": g("dashboard_gmv", "2026-11") / g("dashboard_gmv", "2026-04") - 1,
    "clean_gmv_growth": g("clean_delivered_gmv", "2026-11") / g("clean_delivered_gmv", "2026-04") - 1,
    "netrev_growth": g("net_revenue", "2026-11") / g("net_revenue", "2026-04") - 1,
    "orders_growth": g("clean_delivered_orders", "2026-11") / g("clean_delivered_orders", "2026-04") - 1,
    "net_rev_apr": g("net_revenue", "2026-04"),
    "net_rev_nov": g("net_revenue", "2026-11"),
    "cm_apr": g("total_cm", "2026-04"),
    "cm_sep": g("total_cm", "2026-09"),
    "cm_nov": g("total_cm", "2026-11"),
    "gmv_new_stores_nov": g("gmv_stores_opened_2026", "2026-11"),
    "dash_orders_nov": g("dashboard_orders", "2026-11"),
    "clean_orders_nov": g("clean_delivered_orders", "2026-11"),
    "dup_rows": int(len(dup_rows)),
    "share_loss_orders_nov": float(
        (D.order_month.eq("2026-11") & (D.cm < 0)).sum() / (D.order_month == "2026-11").sum()
    ),
}

# =================================================================== 2. margin bridge Sep -> Nov
GW = C.GATEWAY_RATE


def bridge(m0: str, m1: str) -> pd.DataFrame:
    a, b = D[D.order_month == m0], D[D.order_month == m1]

    def E(df, expr):
        return float(expr(df).mean())

    def delta(expr):
        return E(b, expr) - E(a, expr)

    rows = []
    # Discounts: FEST50 vs other coupons, each net of the gateway fee they save
    for name, mask in [
        ("FEST50 coupon (Rs 150 flat)", lambda x: x.fest),
        ("Other coupons (SAVE30/WELCOME100)", lambda x: ~x.fest),
    ]:
        rows.append(
            (
                name,
                -delta(lambda x, m=mask: x.discount * m(x))
                + GW * delta(lambda x, m=mask: x.discount * m(x) * x.noncod),
            )
        )
    rows.append(
        (
            "Smaller baskets (gross margin on GMV)",
            (1 - C.COGS_RATE) * delta(lambda x: x.gmv) - GW * delta(lambda x: x.gmv * x.noncod),
        )
    )
    rows.append(
        (
            "Delivery / small-cart fees",
            delta(lambda x: x.delivery_fee) - GW * delta(lambda x: x.delivery_fee * x.noncod),
        )
    )

    # Rider cost = 32 + 1.5*min.  E[min] = mean(non-B03) + share_B03 * (mean_B03 - mean_non-B03)
    def min_parts(df):
        nb = df[~df.b03].delivered_minutes.mean()
        return nb, df.b03.mean() * (df[df.b03].delivered_minutes.mean() - nb)

    (n0, e0), (n1, e1) = min_parts(a), min_parts(b)
    rows.append(("Slower delivery, whole network (+min/order)", -C.RIDER_PER_MIN * (n1 - n0)))
    rows.append(("B03 store breakdown (excess minutes)", -C.RIDER_PER_MIN * (e1 - e0)))
    rows.append(("Refund-abuse ring (Hyderabad)", -delta(lambda x: x.refund_amt * x.ring)))
    rows.append(("Normal refunds", -delta(lambda x: x.refund_amt * ~x.ring)))
    br = pd.DataFrame(rows, columns=["cause", "rs_per_order"])
    start, end = a.cm.mean(), b.cm.mean()
    assert abs(start + br.rs_per_order.sum() - end) < 1e-6, "bridge does not add up"
    br.attrs.update(start=start, end=end)
    return br


br = bridge("2026-09", "2026-11")
br["rs_per_month_at_nov_volume"] = br.rs_per_order * (D.order_month == "2026-11").sum()
save(br.set_index("cause"), "margin_bridge_sep_nov")
METRICS["bridge"] = {
    "start": br.attrs["start"],
    "end": br.attrs["end"],
    "rows": br[["cause", "rs_per_order"]].values.tolist(),
}

br_long = bridge("2026-04", "2026-11")
save(br_long.set_index("cause"), "margin_bridge_apr_nov")
METRICS["bridge_apr"] = {
    "start": br_long.attrs["start"],
    "end": br_long.attrs["end"],
    "rows": br_long[["cause", "rs_per_order"]].values.tolist(),
}

# component view by month (for appendix / dashboard)
comp = (
    D.assign(gross_margin=lambda x: x.gmv * (1 - C.COGS_RATE))
    .groupby("order_month")[
        [
            "gmv",
            "gross_margin",
            "discount",
            "delivery_fee",
            "rider_cost",
            "packaging",
            "gateway",
            "refund_amt",
            "cm",
        ]
    ]
    .mean()
)
save(comp, "cm_components_by_month")

# =================================================================== 3. FEST50 verdict
nov = D[D.order_month == "2026-11"]
octnov = D[D.order_month.isin(["2026-10", "2026-11"])]
fest = D[D.fest]
pre_oct_buyers = set(D[D.order_ts_ist < "2026-10-01"].customer_id)
fest_existing_share = fest.customer_id.isin(pre_oct_buyers).mean()

# Incrementality test 1: month-on-month buyer retention (bought in t-1 -> buys in t)
buyers = D.groupby("order_month").customer_id.apply(set)
ret = pd.Series(
    {m: len(buyers[m] & buyers[p]) / len(buyers[p]) for p, m in zip(MONTHS[:-1], MONTHS[1:], strict=True)}
)
opc = D.groupby(["order_month", "customer_id"]).size().groupby("order_month").mean()
base_ret = ret[["2026-06", "2026-07", "2026-08", "2026-09"]].mean()

# Incrementality test 2: mature base (first order Apr-Jul). Spend per buyer is flat while
# orders per buyer jump -> the coupon splits existing baskets, it does not add demand.
first_ts = D.groupby("customer_id").order_ts_ist.min()
mature = D[D.customer_id.map(first_ts) < "2026-08-01"]
mb = mature.groupby("order_month").agg(
    orders=("order_id", "size"), buyers=("customer_id", "nunique"), gmv=("gmv", "sum"), items=("items", "sum")
)
mb["orders_per_buyer"] = mb.orders / mb.buyers
mb["gmv_per_buyer"] = mb.gmv / mb.buyers
mb["items_per_buyer"] = mb["items"] / mb.buyers
mb["gmv_per_order"] = mb.gmv / mb.orders
save(mb, "fest_mature_base")
pre = ["2026-06", "2026-07", "2026-08", "2026-09"]
post = ["2026-10", "2026-11"]

# Split orders: orders needed to carry Nov GMV at the Sep basket size vs actual orders
sep = D[D.order_month == "2026-09"]
split_orders_nov = len(nov) - nov.gmv.sum() / sep.gmv.mean()
per_extra_order_cost = C.RIDER_BASE + C.RIDER_PER_MIN * nov.delivered_minutes.mean() + C.PACKAGING

# Organic sign-ups (no spend) are the cleanest read of any FEST50 pull on new customers
org = CUST[~CUST.is_qa & (CUST.acquisition_channel == "organic")].groupby("signup_month").size()
org_lift = org[post].mean() - org["2026-09"]

fest_n = fest.groupby("order_month").size()


def basket_band(df: pd.DataFrame) -> float:
    """Share of baskets sitting just above the Rs 299 FEST50 minimum."""
    return ((df.gmv >= 299) & (df.gmv < 350)).mean()


def fest_net_cost(n_orders: float) -> float:
    """Rs 150 per FEST50 order, net of the 1.8% gateway fee it saves on prepaid orders."""
    return n_orders * 150 * (1 - GW * nov.noncod.mean())


REPLACEMENT_BUDGET = 1_000_000  # proposed cap for a targeted win-back / first-order offer
METRICS["fest"] = {
    "orders_oct": int(fest_n["2026-10"]),
    "orders_nov": int(fest_n["2026-11"]),
    "share_of_orders_nov": float(nov.fest.mean()),
    "discount_oct_nov": float(fest.discount.sum()),
    "discount_nov": float(fest[fest.order_month == "2026-11"].discount.sum()),
    "cm_per_fest_order": float(octnov[octnov.fest].cm.mean()),
    "cm_per_nonfest_order": float(octnov[~octnov.fest].cm.mean()),
    "existing_share": float(fest_existing_share),
    "min_basket": float(fest.gmv.min()),
    "band_299_349_sep": float(basket_band(sep)),
    "band_299_349_fest": float(basket_band(fest)),
    "ret_base": float(base_ret),
    "ret_oct": float(ret["2026-10"]),
    "ret_nov": float(ret["2026-11"]),
    "mature_gmv_per_buyer_pre": float(mb.loc[pre, "gmv"].sum() / mb.loc[pre, "buyers"].sum()),
    "mature_gmv_per_buyer_post": float(mb.loc[post, "gmv"].sum() / mb.loc[post, "buyers"].sum()),
    "mature_orders_per_buyer_pre": float(mb.loc[pre, "orders"].sum() / mb.loc[pre, "buyers"].sum()),
    "mature_orders_per_buyer_post": float(mb.loc[post, "orders"].sum() / mb.loc[post, "buyers"].sum()),
    "mature_gmv_per_order_pre": float(mb.loc[pre, "gmv"].sum() / mb.loc[pre, "orders"].sum()),
    "mature_gmv_per_order_post": float(mb.loc[post, "gmv"].sum() / mb.loc[post, "orders"].sum()),
    "split_orders_nov": float(split_orders_nov),
    "split_order_handling_cost_nov": float(split_orders_nov * per_extra_order_cost),
    "organic_signups_sep": int(org["2026-09"]),
    "organic_signups_octnov_avg": float(org[post].mean()),
    "organic_lift_per_month": float(org_lift),
    "new_buyers_sep": int((first_ts.dt.to_period("M").astype(str) == "2026-09").sum()),
    "new_buyers_nov": int((first_ts.dt.to_period("M").astype(str) == "2026-11").sum()),
    "fest_net_cost_nov": float(fest_net_cost(fest_n["2026-11"])),
    "replacement_budget": REPLACEMENT_BUDGET,
    "plan_saving_nov": float(fest_net_cost(fest_n["2026-11"]) - REPLACEMENT_BUDGET),
}
save(ret.rename("retention").to_frame().join(opc.rename("orders_per_buyer")), "retention_by_month")

# =================================================================== 4. App v5.0
s = SESS[(SESS.date_ist >= "2026-09-01") & (SESS.date_ist <= "2026-11-30")]
cv = s.groupby(["city", "app_version"])[["sessions", "orders_placed"]].sum().unstack()
cv_conv = cv["orders_placed"] / cv["sessions"] * 100
cv_tab = pd.DataFrame(
    {
        "sessions_4.9": cv["sessions"]["4.9"],
        "sessions_5.0": cv["sessions"]["5.0"],
        "conv_4.9": cv_conv["4.9"],
        "conv_5.0": cv_conv["5.0"],
    }
)
cv_tab["diff_pp"] = cv_tab["conv_5.0"] - cv_tab["conv_4.9"]
cv_tab["share_5.0"] = cv_tab["sessions_5.0"] / (cv_tab["sessions_5.0"] + cv_tab["sessions_4.9"])
save(cv_tab, "app_version_by_city")
tot = s.groupby("app_version")[["sessions", "orders_placed"]].sum()
wdiff = (cv_tab.diff_pp * cv_tab["sessions_5.0"]).sum() / cv_tab["sessions_5.0"].sum()
nov_s = SESS[SESS.date_ist.dt.to_period("M") == "2026-11"]
nov49 = nov_s[nov_s.app_version == "4.9"].sessions.sum()
rollback_loss_nov = nov_s[nov_s.app_version == "5.0"].sessions.sum() * wdiff / 100
rollout_gain_nov = nov49 * wdiff / 100
METRICS["app"] = {
    "conv_49": float(tot.loc["4.9"].orders_placed / tot.loc["4.9"].sessions * 100),
    "conv_50": float(tot.loc["5.0"].orders_placed / tot.loc["5.0"].sessions * 100),
    "within_city_pp": float(wdiff),
    "cities_better": int((cv_tab.diff_pp > 0).sum()),
    "n_cities": int(len(cv_tab)),
    "full_rollout_cities": cv_tab[cv_tab["share_5.0"] > 0.8].index.tolist(),
    "rollback_orders_lost_per_month": float(rollback_loss_nov),
    "rollout_orders_gained_per_month": float(rollout_gain_nov),
}

# =================================================================== 5. Hyderabad refunds
D["hyd"] = D.store_id.str.startswith("H")
rm = D.groupby("order_month").apply(
    lambda x: pd.Series(
        {
            "ring_refunds": x[x.ring].refund_amt.sum(),
            "other_refunds": x[~x.ring].refund_amt.sum(),
            "ring_orders": x.ring.sum(),
            "ring_cm": x[x.ring].cm.sum(),
            "hyd_refund_rate": (x[x.hyd].refund_amt > 0).mean(),
            "rest_refund_rate": (x[~x.hyd].refund_amt > 0).mean(),
        }
    ),
    include_groups=False,
)
save(rm, "refunds_by_month")
ring_o = D[D.ring]
ring_first = CUST[CUST.customer_id.isin(RING_ACCTS)].signup_ts_ist.min()
ring_ref_rows = REF[REF.order_id.isin(O_ALL[O_ALL.customer_id.isin(RING_ACCTS)].order_id)]
METRICS["refunds"] = {
    "ring_total": float(ring_ref_rows.amount_inr.sum()),
    "ring_accounts": len(RING_ACCTS),
    "ring_devices": len(RING_DEVICES),
    "ring_riders": RING_RIDERS,
    "ring_reason_item_missing_share": float((ring_ref_rows.reason == "item_missing").mean()),
    "ring_share_of_all_refunds_since_aug": float(
        ring_ref_rows.amount_inr.sum() / REF[REF.refund_ts_ist >= "2026-08-01"].amount_inr.sum()
    ),
    "ring_refund_to_gmv": float(ring_o.refund_amt.sum() / ring_o.gmv.sum()),
    "ring_orders_via_ring_riders": float(ring_o.rider_id.isin(RING_RIDERS).mean()),
    "ring_monthly_refunds_oct_nov": float(rm.loc[["2026-10", "2026-11"], "ring_refunds"].mean()),
    "ring_monthly_cm_oct_nov": float(rm.loc[["2026-10", "2026-11"], "ring_cm"].mean()),
    "ring_first_signup": str(ring_first.date()),
    "hyd_refund_rate_nov": float(rm.loc["2026-11", "hyd_refund_rate"]),
    "rest_refund_rate_nov": float(rm.loc["2026-11", "rest_refund_rate"]),
    "rider_refund_rate_ring": float(D[D.rider_id.isin(RING_RIDERS)].refund_amt.gt(0).mean()),
    "rider_refund_rate_other": float(D[~D.rider_id.isin(RING_RIDERS)].refund_amt.gt(0).mean()),
    "ring_fest_discount_nov": float(nov[nov.ring & nov.fest].discount.sum()),
    "ring_orders_nov": int(nov.ring.sum()),
    "ring_signup_channels": CUST[CUST.customer_id.isin(RING_ACCTS)]
    .acquisition_channel.value_counts()
    .to_dict(),
}

# =================================================================== 6. Stores
st = nov.groupby("store_id").agg(
    orders=("cm", "size"),
    cm_per_order=("cm", "mean"),
    late_share=("late", "mean"),
    avg_minutes=("delivered_minutes", "mean"),
    refund_per_order=("refund_amt", "mean"),
)
st = st.join(STORES.set_index("store_id")[["city", "open_date", "current_pickers", "area_sqft"]])
st["orders_per_picker_day"] = st.orders / 30 / st.current_pickers
save(st.sort_values("late_share", ascending=False), "stores_nov")
wk = D[D.b03].groupby("order_week").agg(orders=("late", "size"), late_share=("late", "mean"))
save(wk, "b03_weekly")

# Cost of late first orders: repeat-rate gap (A5) applied to Nov new buyers, valued at CM of repeaters
new_cust = CUST[(~CUST.is_qa) & (CUST.signup_ts_ist >= "2026-04-01")].customer_id
x = D[D.customer_id.isin(new_cust)].sort_values(["customer_id", "order_ts_ist"])
first = x.groupby("customer_id").head(1).set_index("customer_id")
second = x.groupby("customer_id").nth(1).set_index("customer_id").order_ts_ist
first["rep"] = (second.reindex(first.index) - first.order_ts_ist).dt.total_seconds() / 3600 <= 720
f_ = first[(first.order_ts_ist < "2026-09-01")]
rep_gap = f_[~f_.late].rep.mean() - f_[f_.late].rep.mean()
b03_nov = nov[nov.b03]
nb = nov[~nov.b03].delivered_minutes.mean()
b03_excess_rider = (b03_nov.delivered_minutes.mean() - nb) * C.RIDER_PER_MIN * len(b03_nov)
late_b03_first = first[(first.store_id == "B03") & (first.order_month == "2026-11")]
METRICS["stores"] = {
    "b03_late_nov": float(st.loc["B03", "late_share"]),
    "network_late_ex_b03_nov": float(nov[~nov.b03].late.mean()),
    "b03_minutes_nov": float(b03_nov.delivered_minutes.mean()),
    "network_minutes_ex_b03_nov": float(nb),
    "b03_pickers": int(st.loc["B03", "current_pickers"]),
    "b03_orders_per_picker": float(st.loc["B03", "orders_per_picker_day"]),
    "median_orders_per_picker": float(st.orders_per_picker_day.median()),
    "b03_break_week": "2026-09-07",
    "repeat_gap_pp": float(rep_gap * 100),
    "b03_excess_rider_cost_nov": float(b03_excess_rider),
    "b03_new_buyers_nov": int(len(late_b03_first)),
    "b03_late_first_nov": int(late_b03_first.late.sum()),
    "stores_cm_range_ex_hyd_b03": [
        float(st.drop(["B03", "H02", "H03"]).cm_per_order.min()),
        float(st.drop(["B03", "H02", "H03"]).cm_per_order.max()),
    ],
    "minutes_sep": float(sep.delivered_minutes.mean()),
    "minutes_nov": float(nov.delivered_minutes.mean()),
    "late_sep": float(sep.late.mean()),
    "late_nov": float(nov.late.mean()),
}

# =================================================================== 7. Marketing channels
paid = ["google_ads", "meta_ads", "referral", "influencer"]
sp = MKT.pivot_table(index="m", columns="channel", values="spend_inr", aggfunc="sum").reindex(MONTHS)
c_ok = CUST[~CUST.is_qa]
su = c_ok.pivot_table(
    index="signup_month", columns="acquisition_channel", values="customer_id", aggfunc="count"
).reindex(MONTHS)
cac = sp[paid] / su[paid]
save(cac, "cac_by_month")
save(sp, "spend_by_month")
# 60-day value per acquired customer. Like-for-like cohort: Sep 2026 sign-ups - the first month in which
# all five channels ran, and every account still has >= 60 days of history. Ring shown separately.
cc = c_ok[c_ok.signup_month == "2026-09"].copy()
dd = D.merge(cc[["customer_id", "signup_ts_ist"]], on="customer_id")
dd = dd[(dd.order_ts_ist - dd.signup_ts_ist).dt.days < 60]
v = dd.groupby("customer_id").agg(o60=("cm", "size"), cm60=("cm", "sum"), gmv60=("gmv", "sum"))
cc = cc.join(v, on="customer_id").fillna({"o60": 0, "cm60": 0, "gmv60": 0})
cc["ring"] = cc.customer_id.isin(RING_ACCTS)
chan = cc.groupby("acquisition_channel").agg(
    signups=("customer_id", "size"),
    ring_accounts=("ring", "sum"),
    orders_60d=("o60", "mean"),
    gmv_60d=("gmv60", "mean"),
)
chan["cm_60d_ex_ring"] = cc[~cc.ring].groupby("acquisition_channel").cm60.mean()
chan["cm_60d_incl_ring"] = cc.groupby("acquisition_channel").cm60.mean()
oct_cac = cac.loc["2026-10"]
chan["cac_oct"] = oct_cac
chan["cac_nov"] = cac.loc["2026-11"]
chan["spend_nov"] = sp.loc["2026-11"]
save(chan, "channel_quality")
METRICS["marketing"] = {
    "cac_oct": oct_cac.round(2).to_dict(),
    "cac_nov": cac.loc["2026-11"].round(2).to_dict(),
    "spend_nov": sp.loc["2026-11"].round(0).to_dict(),
    "spend_total_nov": float(sp.loc["2026-11"].sum()),
    "influencer_spend_oct": float(sp.loc["2026-10", "influencer"]),
    "influencer_signups_oct": int(su.loc["2026-10", "influencer"]),
    "organic_share_signups": float((c_ok.acquisition_channel == "organic").mean()),
    "orders_60d": chan.orders_60d.round(2).to_dict(),
    "cm_60d_ex_ring": chan.cm_60d_ex_ring.round(2).to_dict(),
}

# =================================================================== 8. 90-day plan (Rs/month, Nov run-rate)
cm_nonfest_pre = float(sep.cm.mean())
infl_nov = float(sp.loc["2026-11", "influencer"])
ref_cac = float(cac.loc["2026-11", "referral"])
inf_cac = float(cac.loc["2026-11", "influencer"])
infl_signups_nov = float(su.loc["2026-11", "influencer"])
mkt_saving = infl_nov - infl_signups_nov * ref_cac  # same sign-ups bought through referral
ops_saving = (
    -float(
        br.set_index("cause")
        .loc[["Slower delivery, whole network (+min/order)"], "rs_per_month_at_nov_volume"]
        .sum()
    )
    + b03_excess_rider
)
plan = [
    (
        "1. Replace blanket FEST50 with a capped, targeted offer",
        METRICS["fest"]["plan_saving_nov"],
        "Discount Rs/order and FEST share weekly; GMV per buyer must hold (~Rs 950/month); "
        "10% holdout cell to read true incrementality; CM/order > Rs 0 by week 4",
    ),
    (
        "2. Shut the Hyderabad refund ring; add refund controls",
        -METRICS["refunds"]["ring_monthly_cm_oct_nov"],
        "H02/H03 refund rate back to network ~3%; item_missing refunds per rider per week; "
        "refund Rs per order",
    ),
    (
        "3. Finish the v5.0 rollout to every city (no rollback)",
        rollout_gain_nov * cm_nonfest_pre,
        "Staged city rollout with 4.9 holdback; same-city conversion 5.0 vs 4.9 daily; orders/session",
    ),
    (
        "4. Move influencer budget to referral, with device checks",
        mkt_saving,
        "CAC by channel monthly; sign-ups per Rs 1 lakh; share of new accounts on an already-seen device_id",
    ),
    (
        "5. Fix B03 and add picker capacity where minutes are rising",
        ops_saving,
        "B03 weekly late share < 6%; network avg minutes back to 10.5; 30-day repeat of first-time buyers",
    ),
]
plan_df = pd.DataFrame(plan, columns=["action", "monthly_rs_impact", "how_measured"])
save(plan_df.set_index("action"), "plan_90d")
METRICS["plan"] = plan_df.values.tolist()
METRICS["plan_extra"] = {
    "influencer_nov_spend": infl_nov,
    "referral_cac_nov": ref_cac,
    "influencer_cac_nov": inf_cac,
    "infl_signups_nov": infl_signups_nov,
    "ops_saving": ops_saving,
    "rollout_orders": rollout_gain_nov,
    "cm_per_order_sep": cm_nonfest_pre,
}

with open(TAB / "metrics.json", "w") as fh:
    json.dump(METRICS, fh, indent=2, default=float)

if __name__ == "__main__":
    pd.set_option("display.width", 200)
    print(rec.round(0).to_string())
    print("\nBridge Sep->Nov", round(br.attrs["start"], 2), "->", round(br.attrs["end"], 2))
    print(br.round(2).to_string())
    print("\nBridge Apr->Nov", round(br_long.attrs["start"], 2), "->", round(br_long.attrs["end"], 2))
    print(br_long.round(2).to_string())
    for k in ["dashboard", "fest", "app", "refunds", "stores", "marketing", "plan_extra"]:
        print(f"\n[{k}]", json.dumps(METRICS[k], indent=1, default=float))
    print(chan.round(2).to_string())
    print(plan_df.to_string())

# =================================================================== 9. dashboard aggregates
# Store x month sums of every bridge ingredient, so the dashboard can rebuild the bridge
# for any month pair and any city without row-level data (raw data is not redistributed).
agg = (
    D.assign(
        disc_fest=D.discount * D.fest,
        disc_other=D.discount * ~D.fest,
        gw_disc_fest=D.discount * D.fest * D.noncod,
        gw_disc_other=D.discount * ~D.fest * D.noncod,
        gw_gmv=D.gmv * D.noncod,
        gw_fee=D.delivery_fee * D.noncod,
        refund_ring=D.refund_amt * D.ring,
        refund_other=D.refund_amt * ~D.ring,
        refunded=D.refund_amt > 0,
        n=1,
    )
    .groupby(["order_month", "store_id"])
    .agg(
        orders=("n", "sum"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        cm=("cm", "sum"),
        minutes=("delivered_minutes", "sum"),
        late=("late", "sum"),
        fest_orders=("fest", "sum"),
        refunded_orders=("refunded", "sum"),
        disc_fest=("disc_fest", "sum"),
        disc_other=("disc_other", "sum"),
        gw_disc_fest=("gw_disc_fest", "sum"),
        gw_disc_other=("gw_disc_other", "sum"),
        gw_gmv=("gw_gmv", "sum"),
        gw_fee=("gw_fee", "sum"),
        refund_ring=("refund_ring", "sum"),
        refund_other=("refund_other", "sum"),
    )
    .reset_index()
    .merge(STORES[["store_id", "city"]], on="store_id")
)
agg.to_csv(TAB / "dash_store_month.csv", index=False)
wk_all = (
    D.groupby(["order_week", "store_id"]).agg(orders=("late", "size"), late=("late", "sum")).reset_index()
)
wk_all.to_csv(TAB / "dash_store_week.csv", index=False)
(
    SESS.assign(month=SESS.date_ist.dt.to_period("M").astype(str))
    .groupby(["month", "city", "app_version"])[["sessions", "orders_placed"]]
    .sum()
    .reset_index()
    .to_csv(TAB / "dash_sessions_month.csv", index=False)
)
