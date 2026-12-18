"""Kirana10 board dashboard (Streamlit).

Reads only aggregated tables from outputs/tables (no row-level data), so it can be hosted publicly.
Run:  streamlit run dashboard/app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

TAB = Path(__file__).resolve().parents[1] / "outputs" / "tables"
BLUE, ORANGE, RED, GRAY, LIGHT = "#257de0", "#f47230", "#ec4647", "#8a8a8a", "#d9d9d9"
COGS, GW, RIDER_BASE, RIDER_MIN, PACK = 0.76, 0.018, 32.0, 1.5, 6.0
MONTH_LABELS = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
MONTH_NAME = {f"2026-{m:02d}": n for m, n in zip(range(4, 12), MONTH_LABELS, strict=True)}

st.set_page_config(page_title="Kirana10 · margin dashboard", layout="wide")


@st.cache_data
def load():
    sm = pd.read_csv(TAB / "dash_store_month.csv")
    wk = pd.read_csv(TAB / "dash_store_week.csv", parse_dates=["order_week"])
    se = pd.read_csv(TAB / "dash_sessions_month.csv", dtype={"app_version": str})
    rec = pd.read_csv(TAB / "dashboard_reconciliation.csv", index_col=0)
    met = json.load(open(TAB / "metrics.json"))
    cac = pd.read_csv(TAB / "cac_by_month.csv", index_col=0)
    chan = pd.read_csv(TAB / "channel_quality.csv", index_col=0)
    plan = pd.read_csv(TAB / "plan_90d.csv")
    return sm, wk, se, rec, met, cac, chan, plan


sm, wk, se, rec, met, cac, chan, plan = load()
cities = sorted(sm.city.unique())


def lakh(x):
    return f"{'−' if x < 0 else ''}₹{abs(x) / 1e5:,.1f} L"


def rupee(x, nd=2):
    """Signed rupee amount with the minus sign before the ₹ symbol."""
    return f"{'−' if x < 0 else ''}₹{abs(x):,.{nd}f}"


def base_layout(fig, h=340, **kw):
    layout = dict(
        height=h,
        margin=dict(l=10, r=10, t=40, b=10),
        plot_bgcolor="white",
        legend=dict(orientation="h", y=1.12, x=0),
        hovermode="x unified",
    )
    layout.update(kw)
    fig.update_layout(**layout)
    fig.update_yaxes(gridcolor="#eee", zeroline=True, zerolinecolor="#999")
    return fig


def bridge(df, m0, m1, b03="B03"):
    """Exact per-order CM bridge from aggregated sums (same algebra as src/part_b.py)."""
    a, b = df[df.order_month == m0], df[df.order_month == m1]
    Na, Nb = a.orders.sum(), b.orders.sum()

    def E(x, col):
        return x[col].sum() / (Na if x is a else Nb)

    def d(col):
        return E(b, col) - E(a, col)

    def min_parts(x, N):
        nb = x[x.store_id != b03]
        bb = x[x.store_id == b03]
        net = nb.minutes.sum() / nb.orders.sum()
        excess = (
            (bb.orders.sum() / N) * (bb.minutes.sum() / bb.orders.sum() - net) if bb.orders.sum() else 0.0
        )
        return net, excess

    (n0, e0), (n1, e1) = min_parts(a, Na), min_parts(b, Nb)
    rows = [
        ("FEST50 coupon", -d("disc_fest") + GW * d("gw_disc_fest")),
        ("Other coupons", -d("disc_other") + GW * d("gw_disc_other")),
        ("Basket size (gross margin)", (1 - COGS) * d("gmv") - GW * d("gw_gmv")),
        ("Delivery fees", d("delivery_fee") - GW * d("gw_fee")),
        ("Slower delivery (network)", -RIDER_MIN * (n1 - n0)),
        ("B03 excess minutes", -RIDER_MIN * (e1 - e0)),
        ("Refund ring", -d("refund_ring")),
        ("Normal refunds", -d("refund_other")),
    ]
    return a.cm.sum() / Na, b.cm.sum() / Nb, rows


# ------------------------------------------------------------------ sidebar
st.sidebar.title("Kirana10")
st.sidebar.caption(
    "Clean data: de-duplicated, no QA/S000 test orders, paise fixed, IST months. Apr–Nov 2026."
)
sel_cities = st.sidebar.multiselect("Cities", cities, default=cities)
f = sm[sm.city.isin(sel_cities)] if sel_cities else sm
months = list(MONTH_NAME)

st.title("Kirana10: why we lose money on every order")
k = (
    f.groupby("order_month")[["orders", "gmv", "net_revenue", "cm", "discount", "late", "fest_orders"]]
    .sum()
    .reindex(months)
)
cm_per_order = k.cm / k.orders
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric(
    "Nov clean orders",
    f"{k.loc['2026-11', 'orders']:,.0f}",
    f"{k.loc['2026-11', 'orders'] / k.loc['2026-04', 'orders'] - 1:+.0%} vs Apr",
)
c2.metric(
    "Nov GMV",
    f"₹{k.loc['2026-11', 'gmv'] / 1e7:.2f} Cr",
    f"{k.loc['2026-11', 'gmv'] / k.loc['2026-04', 'gmv'] - 1:+.0%} vs Apr",
)
c3.metric(
    "Nov net revenue",
    f"₹{k.loc['2026-11', 'net_revenue'] / 1e7:.2f} Cr",
    f"{k.loc['2026-11', 'net_revenue'] / k.loc['2026-04', 'net_revenue'] - 1:+.0%} vs Apr",
)
c4.metric(
    "Nov CM per order",
    rupee(cm_per_order["2026-11"]),
    f"{'-' if cm_per_order['2026-11'] < cm_per_order['2026-09'] else '+'}₹"
    f"{abs(cm_per_order['2026-11'] - cm_per_order['2026-09']):.2f} vs Sep",
    delta_color="normal",
)
c5.metric("Nov total CM", lakh(k.loc["2026-11", "cm"]))

tabs = st.tabs(
    [
        "Trust the dashboard",
        "Margin bridge",
        "FEST50",
        "App v5.0",
        "Refunds",
        "Stores",
        "Marketing",
        "90-day plan",
    ]
)

# ------------------------------------------------------------------ 1
with tabs[0]:
    st.subheader("BI dashboard vs clean data (all cities)")
    st.caption(
        "The BI figure sums every row: duplicates, QA/lab test orders and cancelled orders. "
        "It matches the CEO's ₹2.04 Cr / ₹3.70 Cr exactly."
    )
    x = [MONTH_NAME[m] for m in rec.index]
    fig = go.Figure()
    fig.add_bar(x=x, y=rec.dashboard_gmv / 1e7, name="BI dashboard GMV", marker_color=LIGHT)
    fig.add_bar(x=x, y=rec.clean_delivered_gmv / 1e7, name="Clean delivered GMV", marker_color=BLUE)
    fig.add_scatter(x=x, y=rec.net_revenue / 1e7, name="Net revenue", line=dict(color=ORANGE, width=3))
    fig.update_traces(hovertemplate="₹%{y:.3f} Cr")
    st.plotly_chart(base_layout(fig, yaxis_title="₹ crore"), use_container_width=True)
    t = rec[
        [
            "dashboard_gmv",
            "less_duplicates",
            "less_test_orders",
            "less_cancelled",
            "clean_delivered_gmv",
            "dashboard_orders",
            "clean_delivered_orders",
            "net_revenue",
            "total_cm",
        ]
    ].copy()
    t.index = x
    money = [
        "dashboard_gmv",
        "less_duplicates",
        "less_test_orders",
        "less_cancelled",
        "clean_delivered_gmv",
        "net_revenue",
        "total_cm",
    ]
    t[money] = t[money] / 1e5
    t = t.rename(
        columns={
            "dashboard_gmv": "Dashboard GMV (₹ L)",
            "less_duplicates": "Duplicates (₹ L)",
            "less_test_orders": "Test orders (₹ L)",
            "less_cancelled": "Cancelled (₹ L)",
            "clean_delivered_gmv": "Clean GMV (₹ L)",
            "dashboard_orders": "Dashboard orders",
            "clean_delivered_orders": "Clean orders",
            "net_revenue": "Net revenue (₹ L)",
            "total_cm": "Total CM (₹ L)",
        }
    )
    st.dataframe(
        t.style.format(
            {c: "{:,.1f}" for c in t.columns if "₹" in c}
            | {"Dashboard orders": "{:,.0f}", "Clean orders": "{:,.0f}"}
        ),
        use_container_width=True,
    )
    fig = go.Figure(
        go.Bar(
            x=[MONTH_NAME[m] for m in months],
            y=k.cm / 1e5,
            marker_color=[BLUE if v >= 0 else RED for v in k.cm],
            hovertemplate="₹%{y:,.1f} lakh<extra></extra>",
        )
    )
    st.plotly_chart(
        base_layout(
            fig, 280, title="Total contribution margin by month (selected cities)", yaxis_title="₹ lakh"
        ),
        use_container_width=True,
    )

# ------------------------------------------------------------------ 2
with tabs[1]:
    st.subheader("Margin bridge: pick any two months")
    a_, b_ = st.columns(2)
    m0 = a_.selectbox("From", months, index=5, format_func=MONTH_NAME.get)
    m1 = b_.selectbox("To", months, index=7, format_func=MONTH_NAME.get)
    s0, s1, rows = bridge(f, m0, m1)
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["absolute"] + ["relative"] * len(rows) + ["total"],
            x=[f"{MONTH_NAME[m0]} CM/order"] + [r[0] for r in rows] + [f"{MONTH_NAME[m1]} CM/order"],
            y=[s0] + [r[1] for r in rows] + [0],
            text=[f"{s0:.2f}"] + [f"{r[1]:+.2f}" for r in rows] + [f"{s1:.2f}"],
            increasing=dict(marker_color=BLUE),
            decreasing=dict(marker_color=RED),
            totals=dict(marker_color=GRAY),
            connector=dict(line=dict(color="#bbb", dash="dot")),
            hovertemplate="%{x}: ₹%{y:.2f}<extra></extra>",
        )
    )
    st.plotly_chart(
        base_layout(
            fig,
            470,
            yaxis_title="₹ per delivered order",
            hovermode="closest",
            margin=dict(l=10, r=10, t=40, b=110),
        )
        .update_traces(textposition="outside", cliponaxis=False)
        .update_yaxes(
            range=[
                min(0, s0, s1, *(s0 + sum(r[1] for r in rows[: i + 1]) for i in range(len(rows)))) - 18,
                max(0, s0, s1, *(s0 + sum(r[1] for r in rows[: i + 1]) for i in range(len(rows)))) + 12,
            ]
        ),
        use_container_width=True,
    )
    st.caption(
        f"Bars add up exactly: {s0:.2f} + ({sum(r[1] for r in rows):+.2f}) = {s1:.2f}. "
        "Each cause carries its own 1.8% gateway effect."
    )
    st.dataframe(
        pd.DataFrame(rows, columns=["cause", "₹ per order"]).set_index("cause").style.format("{:+.2f}"),
        use_container_width=True,
    )

# ------------------------------------------------------------------ 3
with tabs[2]:
    fm = met["fest"]
    st.subheader("FEST50 splits baskets; it does not add demand")
    c = st.columns(4)
    c[0].metric("FEST50 discount Oct–Nov", lakh(fm["discount_oct_nov"]))
    c[1].metric("CM per FEST50 order", rupee(fm["cm_per_fest_order"]))
    c[2].metric("Orders by existing customers", f"{fm['existing_share']:.1%}")
    c[3].metric(
        "Baskets at ₹299–349",
        f"{fm['band_299_349_fest']:.0%}",
        f"vs {fm['band_299_349_sep']:.0%} before",
        delta_color="off",
    )
    mb = pd.read_csv(TAB / "fest_mature_base.csv", index_col=0)
    cols = st.columns(3)
    for col, (fld, ttl) in zip(
        cols,
        [
            ("gmv_per_buyer", "Spend per buyer / month (₹)"),
            ("orders_per_buyer", "Orders per buyer / month"),
            ("gmv_per_order", "Basket size (₹)"),
        ],
        strict=True,
    ):
        fig = go.Figure(
            go.Bar(
                x=[MONTH_NAME[m] for m in mb.index],
                y=mb[fld],
                marker_color=[ORANGE if m in ("2026-10", "2026-11") else BLUE for m in mb.index],
            )
        )
        col.plotly_chart(base_layout(fig, 260, title=ttl), use_container_width=True)
    st.caption("Customers acquired Apr–Jul. Orange = FEST50 months. Same spend, more and smaller orders.")
    sh = f.groupby("order_month")[["fest_orders", "orders", "disc_fest"]].sum().reindex(months)
    fig = go.Figure(
        go.Bar(
            x=[MONTH_NAME[m] for m in months],
            y=sh.disc_fest / 1e5,
            marker_color=ORANGE,
            hovertemplate="₹%{y:,.1f} lakh<extra></extra>",
        )
    )
    st.plotly_chart(
        base_layout(fig, 260, title="FEST50 discount given, selected cities (₹ lakh)"),
        use_container_width=True,
    )

# ------------------------------------------------------------------ 4
with tabs[3]:
    st.subheader("v5.0 vs 4.9: compare within a city, not pooled")
    ms = st.multiselect("Months", months[5:], default=months[5:], format_func=MONTH_NAME.get)
    s = se[se.month.isin(ms) & se.city.isin(sel_cities or cities)]
    p = s.groupby(["city", "app_version"])[["sessions", "orders_placed"]].sum().unstack()
    conv = p["orders_placed"] / p["sessions"] * 100
    if "5.0" in conv:
        diff = (conv["5.0"] - conv["4.9"]).dropna()
        w = p["sessions"]["5.0"].reindex(diff.index)
        pooled = s.groupby("app_version")[["sessions", "orders_placed"]].sum()
        pc = pooled.orders_placed / pooled.sessions * 100
        c = st.columns(3)
        c[0].metric("Pooled conversion v4.9", f"{pc['4.9']:.3f}%")
        c[1].metric(
            "Pooled conversion v5.0",
            f"{pc['5.0']:.3f}%",
            f"{pc['5.0'] - pc['4.9']:+.3f} pp (misleading)",
            delta_color="off",
        )
        c[2].metric(
            "Within-city difference",
            f"{(diff * w).sum() / w.sum():+.3f} pp",
            "v5.0 better" if (diff * w).sum() > 0 else "v5.0 worse",
        )
        fig = go.Figure()
        fig.add_bar(y=conv.index, x=conv["4.9"], name="v4.9", orientation="h", marker_color=LIGHT)
        fig.add_bar(y=conv.index, x=conv["5.0"], name="v5.0", orientation="h", marker_color=BLUE)
        fig.update_traces(hovertemplate="%{x:.3f}%")
        st.plotly_chart(
            base_layout(fig, 380, xaxis_title="conversion %", hovermode="y unified"), use_container_width=True
        )

# ------------------------------------------------------------------ 5
with tabs[4]:
    rf = met["refunds"]
    st.subheader("Hyderabad refund ring")
    c = st.columns(4)
    c[0].metric("Refunded to ring", f"₹{rf['ring_total']:,.0f}")
    c[1].metric("Accounts / phones", f"{rf['ring_accounts']} / {rf['ring_devices']}")
    c[2].metric(
        "Ring riders' refund rate",
        f"{rf['rider_refund_rate_ring']:.1%}",
        f"others {rf['rider_refund_rate_other']:.1%}",
        delta_color="off",
    )
    c[3].metric("Share of refunds since Aug", f"{rf['ring_share_of_all_refunds_since_aug']:.0%}")
    st.caption("Riders: " + ", ".join(rf["ring_riders"]) + ". 100% of claims are 'item_missing'.")
    r = f.groupby("order_month")[["refund_ring", "refund_other"]].sum().reindex(months)
    fig = go.Figure()
    fig.add_bar(
        x=[MONTH_NAME[m] for m in months], y=r.refund_other / 1e5, name="Other refunds", marker_color=BLUE
    )
    fig.add_bar(x=[MONTH_NAME[m] for m in months], y=r.refund_ring / 1e5, name="Ring", marker_color=RED)
    fig.update_traces(hovertemplate="₹%{y:,.1f} lakh")
    st.plotly_chart(base_layout(fig, 320, barmode="stack", yaxis_title="₹ lakh"), use_container_width=True)

# ------------------------------------------------------------------ 6
with tabs[5]:
    st.subheader("Store operations")
    stores = sorted(f.store_id.unique())
    pick = st.selectbox(
        "Store for weekly late share", stores, index=stores.index("B03") if "B03" in stores else 0
    )
    w = wk[wk.store_id == pick].assign(share=lambda x: x.late / x.orders)
    w = w[w.orders > 100]
    fig = go.Figure(
        go.Bar(
            x=w.order_week,
            y=w.share * 100,
            marker_color=[RED if v > 0.25 else BLUE for v in w.share],
            hovertemplate="week of %{x|%d %b}: %{y:.1f}% late<extra></extra>",
        )
    )
    fig.add_hline(y=25, line_dash="dash", line_color="#666")
    st.plotly_chart(
        base_layout(fig, 300, yaxis_title="% late", yaxis_range=[0, 100], hovermode="closest"),
        use_container_width=True,
    )
    mon = st.selectbox("Month for store table", months, index=7, format_func=MONTH_NAME.get)
    t = f[f.order_month == mon].set_index("store_id")
    tbl = pd.DataFrame(
        {
            "city": t.city,
            "orders": t.orders,
            "late %": t.late / t.orders * 100,
            "avg minutes": t.minutes / t.orders,
            "CM/order ₹": t.cm / t.orders,
            "refund/order ₹": (t.refund_ring + t.refund_other) / t.orders,
        }
    ).sort_values("late %", ascending=False)
    st.dataframe(
        tbl.style.format(
            {
                "orders": "{:,.0f}",
                "late %": "{:.1f}",
                "avg minutes": "{:.2f}",
                "CM/order ₹": "{:+.2f}",
                "refund/order ₹": "{:.2f}",
            }
        ),
        use_container_width=True,
    )

# ------------------------------------------------------------------ 7
with tabs[6]:
    st.subheader("Customer acquisition cost by channel (₹ per non-QA sign-up)")
    cc = cac.reindex(months)
    fig = go.Figure()
    for ch, col in [("referral", BLUE), ("meta_ads", ORANGE), ("google_ads", "#00b894"), ("influencer", RED)]:
        fig.add_scatter(
            x=[MONTH_NAME[m] for m in cc.index],
            y=cc[ch],
            name=ch,
            mode="lines+markers",
            line=dict(color=col, width=2),
        )
    fig.update_traces(hovertemplate="₹%{y:,.2f}")
    st.plotly_chart(
        base_layout(fig, 340, yaxis_type="log", yaxis_title="₹ (log scale)"), use_container_width=True
    )
    st.caption(
        "Log scale because influencer CAC is 10–30× the others. "
        "Customer quality is flat across channels (Sep sign-ups, first 60 days):"
    )
    st.dataframe(
        chan[
            ["signups", "orders_60d", "gmv_60d", "ring_accounts", "cac_oct", "cac_nov", "spend_nov"]
        ].style.format("{:,.2f}", na_rep="—"),
        use_container_width=True,
    )

# ------------------------------------------------------------------ 8
with tabs[7]:
    st.subheader("90-day plan, ranked by monthly ₹ impact (November run-rate)")
    fig = go.Figure(
        go.Bar(
            y=plan.action[::-1],
            x=plan.monthly_rs_impact[::-1] / 1e5,
            orientation="h",
            marker_color=BLUE,
            text=[lakh(v) for v in plan.monthly_rs_impact[::-1]],
            textposition="outside",
            hovertemplate="₹%{x:,.1f} lakh<extra></extra>",
            cliponaxis=False,
        )
    )
    st.plotly_chart(
        base_layout(fig, 330, hovermode="closest", xaxis_title="₹ lakh per month"), use_container_width=True
    )
    st.dataframe(
        plan.assign(how_measured=plan.how_measured.str.replace("Rs ", "₹"))
        .rename(
            columns={
                "action": "Action",
                "monthly_rs_impact": "₹ / month",
                "how_measured": "How we measure it",
            }
        )
        .set_index("Action")
        .style.format({"₹ / month": lakh}),
        use_container_width=True,
    )

st.caption(
    "Source: github.com/SDP42/kirana10-analytics-challenge · aggregated tables only · "
    "fictional Hack4Hack dataset"
)
