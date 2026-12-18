"""Load the six raw CSVs and build clean, analysis-ready tables.

Cleaning rules (problem statement "Clean data"):
  1. exact duplicate rows removed (ingestion retries)
  2. QA test accounts and lab store S000 removed
  3. every amount in rupees (Pune POS paise fix)
All timestamps are converted from UTC to IST before any date logic.

Run:  python src/clean.py   -> writes data/clean/*.parquet and a cleaning log
"""
import pandas as pd
import numpy as np

import config as C


def to_ist(s: pd.Series) -> pd.Series:
    """UTC ISO strings -> naive IST timestamps."""
    return pd.to_datetime(s, utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)


def load_raw():
    d = C.RAW_DIR
    return {
        "orders": pd.read_csv(d / "orders.csv", dtype={"rider_id": str, "coupon_code": str}),
        "customers": pd.read_csv(d / "customers.csv", dtype={"pincode": str}),
        "refunds": pd.read_csv(d / "refunds.csv"),
        "stores": pd.read_csv(d / "stores.csv", parse_dates=["open_date"]),
        "marketing": pd.read_csv(d / "marketing_spend.csv", parse_dates=["date_ist"]),
        "sessions": pd.read_csv(d / "app_sessions_daily.csv", parse_dates=["date_ist"],
                                dtype={"app_version": str}),
    }


def add_time_cols(df: pd.DataFrame, ts_col: str, prefix: str) -> pd.DataFrame:
    ist = to_ist(df[ts_col])
    df[f"{prefix}_ts_ist"] = ist
    df[f"{prefix}_date"] = ist.dt.normalize()
    df[f"{prefix}_month"] = ist.dt.to_period("M").astype(str)
    df[f"{prefix}_week"] = (ist.dt.normalize() - pd.to_timedelta(ist.dt.weekday, unit="D"))
    return df


def fix_paise(o: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    mask = o.store_id.isin(C.PAISE_STORES) & (o.order_ts_ist >= pd.Timestamp(C.PAISE_FROM_IST))
    o.loc[mask, C.MONEY_COLS] = o.loc[mask, C.MONEY_COLS] / 100.0
    return o, mask


def contribution_margin(o: pd.DataFrame) -> pd.DataFrame:
    """Finance cost model, per delivered order. Needs refund_amt already merged."""
    o["net_revenue"] = o.gmv - o.discount + o.delivery_fee
    o["cogs"] = C.COGS_RATE * o.gmv
    o["rider_cost"] = C.RIDER_BASE + C.RIDER_PER_MIN * o.delivered_minutes
    o["packaging"] = C.PACKAGING
    o["gateway"] = np.where(o.payment_method.isin(C.GATEWAY_METHODS),
                            C.GATEWAY_RATE * o.net_revenue, 0.0)
    o["cm"] = (o.net_revenue - o.cogs - o.rider_cost - o.packaging
               - o.gateway - o.refund_amt)
    return o


def build():
    raw = load_raw()
    log = []
    o = raw["orders"].copy()
    log.append(("orders: raw rows", len(o)))

    n = len(o)
    o = o.drop_duplicates()
    log.append(("orders: exact duplicate rows removed", n - len(o)))
    assert not o.order_id.duplicated().any(), "order_id still duplicated after dedupe"

    o = add_time_cols(o, "order_ts_utc", "order")
    o, paise_mask = fix_paise(o)
    log.append(("orders: Pune POS rows converted paise -> rupees", int(paise_mask.sum())))
    o["is_test"] = o.customer_id.str.startswith(C.QA_PREFIX) | (o.store_id == C.LAB_STORE)
    log.append(("orders: test rows (QA account or S000)", int(o.is_test.sum())))

    # Keep the de-duplicated, rupee-fixed table incl. test rows for the dashboard reconciliation
    orders_all = o.copy()

    o = o[~o.is_test].copy()
    log.append(("orders: clean rows (all statuses)", len(o)))

    r = raw["refunds"].copy()
    r = add_time_cols(r, "refund_ts_utc", "refund")
    refund_by_order = r.groupby("order_id").amount_inr.sum().rename("refund_amt")
    o = o.merge(refund_by_order, on="order_id", how="left")
    o["refund_amt"] = o.refund_amt.fillna(0.0)

    o["late"] = o.delivered_minutes > o.promised_minutes + C.LATE_BUFFER_MIN
    deliv = o[o.status == "delivered"].copy()
    deliv = contribution_margin(deliv)
    log.append(("orders: clean delivered", len(deliv)))

    c = raw["customers"].copy()
    c = add_time_cols(c, "signup_ts_utc", "signup")
    c["is_qa"] = c.customer_id.str.startswith(C.QA_PREFIX)

    return {
        "orders_all": orders_all, "orders": o, "delivered": deliv,
        "customers": c, "refunds": r, "stores": raw["stores"],
        "marketing": raw["marketing"], "sessions": raw["sessions"],
    }, log


def save(tables):
    C.CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_pickle(C.CLEAN_DIR / f"{name}.pkl")


def load_clean():
    return {p.stem: pd.read_pickle(p) for p in C.CLEAN_DIR.glob("*.pkl")}


if __name__ == "__main__":
    tables, log = build()
    save(tables)
    C.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log, columns=["step", "rows"]).to_csv(C.TABLES_DIR / "cleaning_log.csv", index=False)
    for step, rows in log:
        print(f"{step:<50} {rows:>10,}")
