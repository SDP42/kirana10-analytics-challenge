"""Static charts for the board report (PNG, light mode, zero-based axes, no dual axes).

Run after part_b.py.  Writes outputs/charts/*.png
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import pandas as pd

import config as C

TAB, OUT = C.TABLES_DIR, C.CHARTS_DIR
OUT.mkdir(parents=True, exist_ok=True)
MET = json.load(open(TAB / "metrics.json"))

# Palette (validated reference instance): categorical slots 1-2, diverging blue<->red, neutral grays
BLUE, ORANGE, RED, GRAY, LIGHT = "#257de0", "#f47230", "#ec4647", "#8a8a8a", "#d9d9d9"
INK, INK2 = "#191919", "#666666"
MON = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]

plt.rcParams.update(
    {
        "font.family": "Helvetica",
        "font.size": 10,
        "axes.edgecolor": LIGHT,
        "axes.labelcolor": INK2,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#eeeeee",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.titlelocation": "left",
        "figure.dpi": 200,
        "savefig.bbox": "tight",
        "legend.frameon": False,
    }
)


def lakh(x, _=None):
    return f"{x / 1e5:,.0f}L" if abs(x) >= 1e5 or x == 0 else f"{x / 1e5:,.1f}L"


def crore(x, _=None):
    return f"{x / 1e7:.1f} Cr"


def save(fig, name):
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


# 1. Dashboard vs clean GMV --------------------------------------------------------
rec = pd.read_csv(TAB / "dashboard_reconciliation.csv", index_col=0)
fig, ax = plt.subplots(figsize=(7.2, 3.2))
x = range(len(MON))
ax.bar(
    [i - 0.2 for i in x], rec.dashboard_gmv, 0.38, color=LIGHT, label="BI dashboard GMV", edgecolor="white"
)
ax.bar(
    [i + 0.2 for i in x],
    rec.clean_delivered_gmv,
    0.38,
    color=BLUE,
    label="Clean delivered GMV",
    edgecolor="white",
)
ax.plot(x, rec.net_revenue, color=ORANGE, lw=2, marker="o", ms=4, label="Net revenue (after discounts)")
ax.set_xticks(list(x), MON)
ax.yaxis.set_major_formatter(mt.FuncFormatter(crore))
ax.set_ylim(0)
ax.set_title("GMV grew 82%, but net revenue grew 41% (₹, by IST month)")
ax.set_ylim(0, 4.4e7)
ax.legend(loc="upper left", ncol=3, fontsize=8)
save(fig, "01_dashboard_vs_clean")

# 2. Total CM by month --------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 2.8))
cm = rec.total_cm
ax.bar(MON, cm, color=[BLUE if v >= 0 else RED for v in cm], width=0.6)
for i, v in enumerate(cm):
    ax.annotate(
        lakh(v),
        (i, v),
        xytext=(0, 3 if v >= 0 else -11),
        textcoords="offset points",
        ha="center",
        fontsize=8,
        color=INK,
    )
ax.axhline(0, color=INK2, lw=0.8)
ax.set_ylim(cm.min() * 1.25, cm.max() * 1.6)
ax.yaxis.set_major_formatter(mt.FuncFormatter(lakh))
ax.set_title("Monthly contribution margin (₹): +13.6 lakh in April, −62.3 lakh in November")
save(fig, "02_total_cm")


# 3. Margin bridge waterfall ---------------------------------------------------------
def waterfall(key, name, title):
    """Horizontal waterfall: rows read top-down, each bar floats from the running total."""
    b = MET[key]
    rows = [(c, v) for c, v in b["rows"] if abs(v) >= 0.005]
    m0, m1 = key_month(key, 0), key_month(key, 1)
    labels = [f"{m0} CM per order"] + [r[0] for r in rows] + [f"{m1} CM per order"]
    fig, ax = plt.subplots(figsize=(7.4, 0.42 * len(labels) + 0.9))
    y = list(range(len(labels)))[::-1]
    ax.barh(y[0], b["start"], color=GRAY, height=0.6)
    run = b["start"]
    for i, (_, v) in enumerate(rows, start=1):
        ax.barh(y[i], v, left=run, color=BLUE if v > 0 else RED, height=0.6)
        ax.plot([run, run], [y[i - 1] - 0.3, y[i] + 0.3], color=INK2, lw=0.6, ls=":")
        edge = min(run, run + v)
        ax.annotate(
            f"{v:+.2f}",
            (edge, y[i]),
            xytext=(-4, 0),
            textcoords="offset points",
            ha="right",
            va="center",
            fontsize=8,
            color=INK,
        )
        run += v
    ax.plot([run, run], [y[-2] - 0.3, y[-1] + 0.3], color=INK2, lw=0.6, ls=":")
    ax.barh(y[-1], b["end"], color=GRAY, height=0.6)
    for yy, v in [(y[0], b["start"]), (y[-1], b["end"])]:
        ax.annotate(
            f"₹{v:.2f}" if v >= 0 else f"−₹{abs(v):.2f}",
            (v, yy),
            xytext=(4 if v >= 0 else -4, 0),
            textcoords="offset points",
            ha="left" if v >= 0 else "right",
            va="center",
            fontsize=8.5,
            color=INK,
            weight="bold",
        )
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(y, labels, fontsize=8.5)
    lo = min(b["end"], min(0, b["start"])) * 1.18
    ax.set_xlim(lo, max(b["start"], 0) + 12)
    ax.set_xlabel("₹ per delivered order   (red = lowers margin, blue = raises it)")
    ax.grid(axis="y", visible=False)
    ax.set_title(title)
    save(fig, name)


def key_month(key, end):
    return {"bridge": ("Sep", "Nov"), "bridge_apr": ("Apr", "Nov")}[key][end]


def wrap(s, w=13):
    out, line = [], ""
    for word in s.split():
        if len(line) + len(word) > w and line:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    out.append(line)
    return "\n".join(out)


waterfall(
    "bridge", "03_bridge_sep_nov", "Margin bridge: CM per order, September to November (₹, bars add up)"
)
waterfall("bridge_apr", "03b_bridge_apr_nov", "Margin bridge: CM per order, April to November (₹)")

# 4. FEST50 order splitting -----------------------------------------------------------
mb = pd.read_csv(TAB / "fest_mature_base.csv", index_col=0)
fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.6))
for ax, col, ttl, fmt in [
    (axs[0], "gmv_per_buyer", "Spend per buyer / month (₹)", "{:.0f}"),
    (axs[1], "orders_per_buyer", "Orders per buyer / month", "{:.2f}"),
    (axs[2], "gmv_per_order", "Basket size (₹ GMV / order)", "{:.0f}"),
]:
    v = mb[col]
    ax.bar(MON, v, color=[ORANGE if m in ("Oct", "Nov") else BLUE for m in MON], width=0.62)
    ax.set_ylim(0, v.max() * 1.18)
    ax.set_title(ttl, fontsize=9)
    ax.tick_params(axis="x", labelsize=7)
    for i in (5, 7):
        ax.annotate(
            fmt.format(v.iloc[i]),
            (i, v.iloc[i]),
            xytext=(0, 2),
            textcoords="offset points",
            ha="center",
            fontsize=7,
            color=INK,
        )
fig.suptitle(
    "Customers acquired Apr–Jul: same spend, more and smaller orders once FEST50 starts (orange)",
    x=0.01,
    ha="left",
    fontsize=10,
    weight="bold",
    color=INK,
    y=1.04,
)
fig.tight_layout()
save(fig, "04_fest_splitting")

# 4b. Basket distribution ------------------------------------------------------------
import clean  # noqa: E402  (heavy load only for this chart)

T = clean.load_clean()
D = T["delivered"]
fig, ax = plt.subplots(figsize=(7.2, 2.6))
bins = range(100, 1001, 20)
sep = D[D.order_month == "2026-09"].gmv
fest = D[(D.coupon_code == "FEST50")].gmv
ax.hist(
    sep,
    bins=bins,
    density=True,
    color=BLUE,
    alpha=0.55,
    label="All orders, September",
    edgecolor="white",
    linewidth=0.5,
)
ax.hist(
    fest,
    bins=bins,
    density=True,
    color=ORANGE,
    alpha=0.75,
    label="FEST50 orders, Oct–Nov",
    edgecolor="white",
    linewidth=0.5,
)
ax.axvline(299, color=INK, lw=1, ls="--")
ax.annotate(
    "₹299 FEST50 minimum",
    (299, ax.get_ylim()[1] * 0.92),
    xytext=(5, 0),
    textcoords="offset points",
    fontsize=8,
)
ax.yaxis.set_major_formatter(mt.PercentFormatter(xmax=1 / 20, decimals=0))
ax.set_ylabel("share of orders per ₹20 bin")
ax.set_xlabel("Basket GMV (₹)")
ax.set_title(
    f"{MET['fest']['band_299_349_fest']:.0%} of FEST50 baskets sit at ₹299–349 "
    f"(vs {MET['fest']['band_299_349_sep']:.0%} of orders before)"
)
ax.legend(fontsize=8)
save(fig, "05_fest_basket")

# 5. App version Simpson's paradox ---------------------------------------------------
av = pd.read_csv(TAB / "app_version_by_city.csv", index_col=0).sort_values("conv_4.9")
fig, ax = plt.subplots(figsize=(7.2, 3.0))
y = range(len(av))
ax.barh([i + 0.2 for i in y], av["conv_4.9"], 0.38, color=LIGHT, label="v4.9", edgecolor="white")
ax.barh([i - 0.2 for i in y], av["conv_5.0"], 0.38, color=BLUE, label="v5.0", edgecolor="white")
for i, (_city, r) in enumerate(av.iterrows()):
    ax.annotate(
        f"+{r.diff_pp:.2f} pp   (5.0 = {r['share_5.0']:.0%} of sessions)",
        (max(r["conv_4.9"], r["conv_5.0"]), i),
        xytext=(4, -3),
        textcoords="offset points",
        fontsize=7.5,
        color=INK,
    )
ax.set_yticks(list(y), av.index)
ax.set_xlim(0, av[["conv_4.9", "conv_5.0"]].max().max() * 1.55)
ax.xaxis.set_major_locator(mt.MultipleLocator(2))
ax.xaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
ax.set_title(
    "v5.0 converts better in all 7 cities; it only looks worse overall "
    f"({MET['app']['conv_50']:.2f}% vs {MET['app']['conv_49']:.2f}%)\n"
    "because it launched first in the low-conversion cities (Sep–Nov)",
    fontsize=10,
)
ax.legend(loc="lower right", fontsize=8)
save(fig, "06_app_simpson")

# 6. Refunds Hyderabad ring -------------------------------------------------------------
rm = pd.read_csv(TAB / "refunds_by_month.csv", index_col=0)
fig, ax = plt.subplots(figsize=(7.2, 2.6))
ax.bar(MON, rm.other_refunds, color=BLUE, width=0.6, label="All other refunds")
ax.bar(
    MON,
    rm.ring_refunds,
    bottom=rm.other_refunds,
    color=RED,
    width=0.6,
    label="126-account ring (4 riders)",
    edgecolor="white",
    linewidth=1,
)
ax.yaxis.set_major_formatter(mt.FuncFormatter(lakh))
ax.set_title("Refunds by month (₹): the ring took ₹20.6 lakh since August")
ax.legend(fontsize=8, loc="upper left")
save(fig, "07_refunds")

# 7. B03 weekly late share --------------------------------------------------------------
wk = pd.read_csv(TAB / "b03_weekly.csv", index_col=0, parse_dates=True)
wk = wk[wk.orders > 200]
fig, ax = plt.subplots(figsize=(7.2, 2.4))
ax.bar(wk.index, wk.late_share, width=5, color=[RED if v > 0.25 else BLUE for v in wk.late_share])
ax.axhline(0.25, color=INK2, lw=0.8, ls="--")
ax.annotate("25%", (wk.index[0], 0.26), fontsize=8, color=INK2)
ax.yaxis.set_major_formatter(mt.PercentFormatter(xmax=1, decimals=0))
ax.set_ylim(0, 1)
ax.set_title("Store B03: share of late deliveries by week; broke in the week of 7 Sep and never recovered")
save(fig, "08_b03_weekly")

# 8. CAC by channel ----------------------------------------------------------------------
cac = MET["marketing"]["cac_oct"]
order = ["referral", "meta_ads", "google_ads", "influencer"]
fig, ax = plt.subplots(figsize=(7.2, 2.3))
ax.barh(
    order[::-1],
    [cac[c] for c in order[::-1]],
    color=[RED if c == "influencer" else BLUE for c in order[::-1]],
    height=0.55,
)
for i, c in enumerate(order[::-1]):
    ax.annotate(
        f"₹{cac[c]:,.0f}", (cac[c], i), xytext=(4, -3), textcoords="offset points", fontsize=8, color=INK
    )
ax.set_xlim(0, max(cac.values()) * 1.15)
ax.set_title("October customer acquisition cost by channel (₹ per sign-up)")
save(fig, "09_cac")

print("charts written:", sorted(p.name for p in OUT.glob("*.png")))
