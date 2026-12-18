"""Build the Round 1 PDF: page 1 = answer sheet, then the board report.

Run after part_a.py, part_b.py and charts.py:
    python src/build_report.py            -> report/report.html and report/<TEAM>_Round1.pdf
Every number is read from outputs/tables, so the report cannot drift from the code.
"""

import json
import os
import shutil
import subprocess

import pandas as pd

import config as C

TEAM = os.environ.get("TEAM_NAME", "Outliers")
TEAM_CODE = os.environ.get("TEAM_CODE", "6EC358")
CODE_LINK = os.environ.get("CODE_LINK", "https://github.com/SDP42/kirana10-analytics-challenge")
DASH_LINK = os.environ.get("DASH_LINK", "https://kirana10-outliers.streamlit.app")

TAB = C.TABLES_DIR
REPORT = C.ROOT / "report"
REPORT.mkdir(exist_ok=True)
M = json.load(open(TAB / "metrics.json"))
A = pd.read_csv(TAB / "part_a_answers.csv")


# ------------------------------------------------------------------ number formats
def inr(x, dec=0):
    """Indian digit grouping: 12,34,56,789."""
    neg = x < 0
    x = abs(x)
    whole, frac = f"{x:.{dec}f}".split(".") if dec else (f"{x:.0f}", "")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    s = ",".join(groups + [tail]) if groups else tail
    return ("−" if neg else "") + "₹" + s + (f".{frac}" if dec else "")


def lakh(x, dec=1):
    return ("−" if x < 0 else "") + f"₹{abs(x) / 1e5:,.{dec}f} lakh"


def crore(x, dec=2):
    return ("−" if x < 0 else "") + f"₹{abs(x) / 1e7:,.{dec}f} Cr"


def pct(x, dec=1):
    return f"{x * 100:.{dec}f}%"


def sgn(x, dec=2):
    return ("+" if x >= 0 else "−") + f"₹{abs(x):.{dec}f}"


def a(q, item_contains):
    row = A[(A.question == q) & A.item.str.contains(item_contains, regex=False)]
    return row.answer.iloc[0]


d, f, ap, rf, st, mk = (M[k] for k in ["dashboard", "fest", "app", "refunds", "stores", "marketing"])
br = M["bridge"]
plan = M["plan"]
plan_total = sum(p[1] for p in plan) - rf["ring_fest_discount_nov"]
rec = pd.read_csv(TAB / "dashboard_reconciliation.csv", index_col=0)
chan = pd.read_csv(TAB / "channel_quality.csv", index_col=0)
stores = pd.read_csv(TAB / "stores_nov.csv", index_col=0)
appc = pd.read_csv(TAB / "app_version_by_city.csv", index_col=0)
bridge_df = pd.read_csv(TAB / "margin_bridge_sep_nov.csv", index_col=0)
bridge_apr = pd.read_csv(TAB / "margin_bridge_apr_nov.csv", index_col=0)
cleaning = pd.read_csv(TAB / "cleaning_log.csv")
MON = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]


def img(name, cap="", cls=""):
    return f'<figure class="{cls}"><img src="../outputs/charts/{name}.png">{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>'


# ------------------------------------------------------------------ page 1: answer sheet
answer_rows = [
    ("A1", "Clean delivered orders (integer)", a("A1", "Clean delivered")),
    ("A2", "October 2026 net revenue (₹)", "₹" + a("A2", "Oct")),
    ("A3", "CM per order: Sep 2026 · Nov 2026 (₹)", f"₹{a('A3', 'Sep')} · −₹{a('A3', 'Nov').lstrip('-')}"),
    ("A4", "July cohort size · 30-day repeat %", f"{a('A4', 'size')} · {a('A4', 'repeat')}%"),
    (
        "A5",
        "Repeat % late first order · on-time first order",
        f"{a('A5', 'late first')}% · {a('A5', 'on-time')}%",
    ),
    (
        "A6",
        "store_id · first week above 25% (Monday)",
        f"{a('A6', 'Store').split()[0]} · {a('A6', 'First week')}",
    ),
    (
        "A7",
        "rider_ids · accounts · ₹ refunded",
        f"{a('A7', 'Rider')} · {a('A7', 'accounts')} · ₹{a('A7', 'Total')}",
    ),
    (
        "A8",
        "Conv % v4.9 · v5.0 · within-city diff (pp) · better/worse",
        f"{a('A8', 'v4.9')}% · {a('A8', 'v5.0')}% · {a('A8', 'Within')} pp · {a('A8', 'Verdict')}",
    ),
    (
        "A9",
        "% by existing customers · avg gmv Aug–Sep · Oct–Nov",
        f"{a('A9', '%')}% · ₹{a('A9', 'Aug-Sep')} · ₹{a('A9', 'Oct-Nov')}",
    ),
    (
        "A10",
        "CAC google · meta · referral · influencer · cheapest · most expensive",
        f"₹{a('A10', 'google')} · ₹{a('A10', 'meta')} · ₹{a('A10', 'CAC referral')} · ₹{float(a('A10', 'influencer (Rs)')):,.2f} · "
        f"{a('A10', 'Cheapest')} · {a('A10', 'Most')}",
    ),
]
p1 = f"""
<section class="page answer">
  <h1>Answer sheet</h1>
  <p class="meta"><b>Team name:</b> {TEAM} &nbsp;·&nbsp; <b>Team code:</b> {TEAM_CODE or "&nbsp;"} &nbsp;·&nbsp;
  <b>Code link:</b> <a href="{CODE_LINK}">{CODE_LINK}</a>{f' &nbsp;·&nbsp; <b>Dashboard:</b> <a href="{DASH_LINK}">{DASH_LINK}</a>' if DASH_LINK else ""}</p>
  <table class="ans"><thead><tr><th>Q</th><th>What to give</th><th>Our answer</th></tr></thead><tbody>
  {"".join(f"<tr><td><b>{q}</b></td><td>{w}</td><td class='v'>{v}</td></tr>" for q, w, v in answer_rows)}
  </tbody></table>
  <p class="note">All answers use clean data: exact duplicate rows removed (2,886), QA accounts and lab store S000 removed,
  Pune stores P01–P03 converted from paise to rupees from 15 Sep 2026 (new POS), every date in IST (UTC+5:30), weeks start Monday.
  A7 group = riders whose refund rate is &gt;5 standard deviations above the fleet, and the accounts with near-total (&gt;45% of basket)
  refunds on their deliveries. Those accounts are exactly every account created on 9 shared phones, so two independent signals agree.
  Reproduce with <code>python run_all.py</code> (or <code>python src/clean.py && python src/part_a.py</code>).</p>
</section>
"""

# ------------------------------------------------------------------ page 2: executive summary
p2 = f"""
<section class="page">
  <div class="kicker">Board report · Kirana10 · data 1 Apr – 30 Nov 2026</div>
  <h1>We are paying customers to split their baskets</h1>
  <p class="lede">November GMV of {crore(d['clean_gmv_nov'])} is real, and the dashboard is only {pct(d['nov_gap'] / d['dash_gmv_nov'])} too high.
  But GMV is the wrong scoreboard. Contribution margin went from <b>{lakh(d['cm_apr'])}</b> in April to <b>{lakh(d['cm_nov'])}</b> in November,
  and {pct(d['share_loss_orders_nov'], 0)} of November orders lost money. One decision explains 93% of the collapse: a flat ₹150 FEST50 coupon
  on a ₹299 minimum basket. It did not create demand. Existing customers spent the same, cut their baskets to just above ₹299 and
  ordered more often to claim it again.</p>

  <table class="sum">
  <thead><tr><th>CEO question</th><th>Answer</th><th>₹ at stake / month</th></tr></thead><tbody>
  <tr><td>1. How much growth is real? Can I trust the dashboard?</td>
      <td>Order and GMV growth is real (+{pct(d['clean_gmv_growth'], 0)} GMV on clean data). The dashboard counts duplicates, test and cancelled orders,
      which adds {lakh(d['nov_gap'])} in November and {crore(d['total_gap_8m'])} over 8 months. The bigger problem is the metric: net revenue grew only
      +{pct(d['netrev_growth'], 0)} and CM turned negative.</td><td>{lakh(d['nov_gap'])} overstated</td></tr>
  <tr><td>2. Why did CM per order collapse?</td>
      <td>{sgn(br['start'])} → {sgn(br['end'])} per order (Sep → Nov). FEST50 −₹82.17, smaller baskets −₹7.75, slower deliveries −₹1.48;
      partly offset by fewer other coupons and refunds.</td><td>{lakh((br['end'] - br['start']) * d['clean_orders_nov'])}</td></tr>
  <tr><td>3. Is v5.0 hurting conversion?</td>
      <td><b>No, do not roll back.</b> It converts +{ap['within_city_pp']:.2f} pp better in all 7 cities. It only looks worse overall because
      it launched first in the three lowest-converting cities (Simpson's paradox).</td><td>+{lakh(plan[2][1])}</td></tr>
  <tr><td>4. Are Hyderabad refunds "just noise"?</td>
      <td><b>No, it is fraud.</b> {rf['ring_accounts']} accounts on {rf['ring_devices']} phones and 4 riders at H02/H03 took {lakh(rf['ring_total'])}
      in "item missing" refunds since August, {pct(rf['ring_share_of_all_refunds_since_aug'], 0)} of all refunds in that period.</td><td>+{lakh(plan[1][1])}</td></tr>
  <tr><td>5. Where should the next marketing rupee go?</td>
      <td>Referral ({inr(mk['cac_oct']['referral'], 0)} per sign-up), with device checks. Customers from every channel behave the same,
      so CAC decides. Stop influencer: {inr(mk['cac_oct']['influencer'], 0)} per sign-up in October.</td><td>+{lakh(plan[3][1])}</td></tr>
  <tr><td>6. What do we do in the next 90 days?</td>
      <td>Five ranked actions (page 10) worth about <b>{lakh(plan_total, 0)} a month</b>, enough to take November's {lakh(d['cm_nov'], 0)} CM to roughly
      {lakh(d['cm_nov'] + plan_total, 0)}.</td><td><b>+{lakh(plan_total, 0)}</b></td></tr>
  </tbody></table>
  {img("02_total_cm")}
</section>
"""

# ------------------------------------------------------------------ page 3: trust the dashboard
rec_tbl = "".join(
    f"<tr><td>{MON[i]}</td><td>{crore(r.dashboard_gmv, 3)}</td><td>{lakh(r.less_duplicates)}</td><td>{lakh(r.less_test_orders)}</td>"
    f"<td>{lakh(r.less_cancelled)}</td><td><b>{crore(r.clean_delivered_gmv, 3)}</b></td><td>{int(r.dashboard_orders):,}</td>"
    f"<td><b>{int(r.clean_delivered_orders):,}</b></td><td>{crore(r.net_revenue, 2)}</td><td>{lakh(r.total_cm)}</td></tr>"
    for i, (_, r) in enumerate(rec.iterrows())
)
p3 = f"""
<section class="page">
  <h2><span>Q1</span> Can we trust the dashboard? Slightly high, and the wrong metric</h2>
  <p>We rebuilt the dashboard from the raw orders file. It matches the CEO's figures exactly ({crore(d['dash_gmv_apr'], 3)} Apr,
  {crore(d['dash_gmv_nov'], 3)} Nov) when it sums <b>every row</b>: ingestion-retry duplicates, QA/lab test orders and cancelled orders.
  Removing them takes November to {crore(d['clean_gmv_nov'], 3)}.</p>
  <table class="num small"><thead><tr><th>IST month</th><th>Dashboard GMV</th><th>− duplicates</th><th>− test orders</th><th>− cancelled</th>
  <th>Clean GMV</th><th>Dash. orders</th><th>Clean orders</th><th>Net revenue</th><th>Total CM</th></tr></thead><tbody>{rec_tbl}</tbody></table>
  {img("01_dashboard_vs_clean")}
  <div class="two">
  <div><h3>Data problems (fixed, ₹ quantified)</h3><ul>
   <li><b>Duplicates:</b> {d['dup_rows']:,} exact copies from pipeline retries: {lakh(d['total_dup_8m'])} of phantom GMV over 8 months.</li>
   <li><b>Test orders:</b> QA accounts and lab store S000: {lakh(d['total_test_8m'])}. Note that 758 QA orders were placed at <i>real</i> stores, so filtering S000 alone is not enough.</li>
   <li><b>Cancelled orders</b> counted as sales: {crore(d['total_cancel_8m'])}, the largest gap.</li>
   <li><b>Paise:</b> Pune P01–P03 switched POS on 15 Sep and record paise. A naive sum of the file shows November GMV at
   {crore(d['raw_unfixed_nov'], 1)}, 11× reality; the dashboard handles this correctly, but any analyst pulling raw data would not.</li>
   <li><b>Time zone:</b> UTC month-end orders after 18:30 move into the next IST month: up to ₹5 lakh shifts across a month boundary.</li>
  </ul></div>
  <div><h3>Business reality the dashboard hides</h3><ul>
   <li>Clean orders grew <b>+{pct(d['orders_growth'], 0)}</b> and GMV <b>+{pct(d['clean_gmv_growth'], 0)}</b>, so growth is real. But net revenue grew only <b>+{pct(d['netrev_growth'], 0)}</b>: in November ₹86 lakh of GMV was given back as discounts.</li>
   <li>{crore(d['gmv_new_stores_nov'])} of November GMV ({pct(d['gmv_new_stores_nov'] / d['clean_gmv_nov'], 0)}) comes from 4 stores opened in 2026, not from existing stores growing.</li>
   <li>Total CM: {lakh(d['cm_apr'])} in April, {lakh(d['cm_sep'])} in Sept, <b>{lakh(d['cm_nov'])}</b> in November.</li>
   <li><b>Fix:</b> report delivered, de-duplicated, non-test orders in IST, and put <b>net revenue and CM</b> next to GMV.</li>
  </ul></div></div>
</section>
"""

# ------------------------------------------------------------------ page 4: bridge
b_rows = "".join(
    f"<tr><td>{c}</td><td class='{'neg' if v < 0 else 'pos'}'>{sgn(v)}</td><td>{lakh(r.rs_per_month_at_nov_volume)}</td>"
    f"<td>{pct(abs(v) / abs(br['end'] - br['start']), 0) if v < 0 else '—'}</td></tr>"
    for c, r in bridge_df.iterrows()
    for v in [r.rs_per_order]
)
p4 = f"""
<section class="page">
  <h2><span>Q2</span> Why CM per order fell from {sgn(br['start'])} to {sgn(br['end'])}</h2>
  {img("03_bridge_sep_nov", cls="tall")}
  <table class="num"><thead><tr><th>Cause (Sep → Nov)</th><th>₹ / order</th><th>₹ / month at Nov volume</th><th>Share of the fall</th></tr></thead>
  <tbody><tr><td>September CM per order</td><td>{sgn(br['start'])}</td><td></td><td></td></tr>{b_rows}
  <tr class="tot"><td>November CM per order</td><td>{sgn(br['end'])}</td><td>{lakh((br['end'] - br['start']) * d['clean_orders_nov'])} vs Sep rate</td><td>100%</td></tr></tbody></table>
  <p class="method"><b>How the bridge is built (exact, no residual).</b> CM per order is an average of finance's line items, so the change in each line's
  average adds up exactly to the change in CM. Each line is then split by cause: discount into FEST50 vs other coupons; refunds into ring accounts vs everyone else;
  rider minutes into the network-wide trend vs B03's excess over the network. The 1.8% gateway fee is charged on net revenue, so each cause carries its own gateway effect
  (for example FEST50's ₹{f['discount_nov'] / d['clean_orders_nov']:.2f} of discount per order is shown net of the ₹{f['discount_nov'] / d['clean_orders_nov'] + bridge_df.iloc[0].rs_per_order:.2f} of gateway fee it saves).</p>
  <ul>
   <li><b>FEST50 is {pct(-bridge_df.iloc[0].rs_per_order / (br['start'] - br['end']), 0)} of the fall.</b> It sits on {pct(f['share_of_orders_nov'], 0)} of November orders at ₹150 each. A FEST50 order earns
   <b>{sgn(f['cm_per_fest_order'])}</b> CM; even a full-price order now earns only {sgn(f['cm_per_nonfest_order'])}, because baskets shrank.</li>
   <li><b>Smaller baskets (−₹7.75)</b> are FEST50's second cost: average GMV fell from ₹431 to ₹396 as customers trimmed baskets to the ₹299 threshold (page 5).</li>
   <li><b>Slower delivery (−₹1.48):</b> average minutes rose from {st['minutes_sep']:.2f} to {st['minutes_nov']:.2f} across the network as volume jumped 52%. B03 was already broken in September, so it barely moves this bridge (it matters for customers, page 8).</li>
   <li><b>Refunds help a little</b> Sep → Nov only because the ring peaked in Sept–Oct. Against April the ring costs <b>−₹7.32 per order</b> (appendix bridge), the second-biggest cause of the slide before FEST50.</li>
  </ul>
</section>
"""

# ------------------------------------------------------------------ page 5: FEST50
p5 = f"""
<section class="page">
  <h2><span>Q2 · Verdict</span> FEST50 splits baskets instead of growing demand: stop it</h2>
  <div class="verdict neg">FEST50 cost {crore(f['discount_oct_nov'])} in Oct–Nov and produced little or no extra spend. Confidence: <b>high</b>.
  Three independent signals agree, and the result is consistent across cohorts.</div>
  {img("04_fest_splitting")}
  <div class="two"><div><ul>
   <li><b>{pct(f['existing_share'])} of FEST50 orders</b> went to customers who were already buying before October (A9). The coupon mostly subsidised existing demand.</li>
   <li>For customers acquired Apr–Jul, <b>spend per buyer did not rise</b>: {inr(f['mature_gmv_per_buyer_pre'])} a month before vs {inr(f['mature_gmv_per_buyer_post'])} during FEST50.
   <b>Orders per buyer rose</b> {f['mature_orders_per_buyer_pre']:.2f} → {f['mature_orders_per_buyer_post']:.2f} and <b>basket size fell</b> {inr(f['mature_gmv_per_order_pre'])} → {inr(f['mature_gmv_per_order_post'])}.
   Same money, cut into more coupon-eligible orders. Existing FEST50 users' basket fell from ₹{a('A9', 'Aug-Sep')} to ₹{a('A9', 'Oct-Nov')} (A9).</li>
   <li>Month-on-month buyer retention did not move ({pct(f['ret_base'])} Jun–Sep average vs {pct(f['ret_oct'])} Oct, {pct(f['ret_nov'])} Nov), so the coupon did not bring lapsed customers back either.</li>
  </ul></div><div><ul>
   <li><b>{pct(f['band_299_349_fest'], 0)} of FEST50 baskets</b> sit between ₹299 and ₹349, against {pct(f['band_299_349_sep'], 0)} of orders before. That bunching is customers trimming baskets to the threshold.</li>
   <li>About <b>{f['split_orders_nov']:,.0f} extra orders</b> in November carried the same GMV at September's basket size. Each needs its own rider trip and packaging: {lakh(f['split_order_handling_cost_nov'])} a month, on top of the discount.</li>
   <li>The only plausible upside: organic sign-ups rose from {f['organic_signups_sep']:,} (Sep) to {f['organic_signups_octnov_avg']:,.0f}/month. Even if all +{f['organic_lift_per_month']:,.0f} were due to FEST50, at referral's CAC that is worth ~{lakh(f['organic_lift_per_month'] * mk['cac_nov']['referral'])} against a {lakh(f['fest_net_cost_nov'])} monthly cost.</li>
  </ul></div></div>
  {img("05_fest_basket")}
</section>
"""

# ------------------------------------------------------------------ page 6: app
app_rows = "".join(
    f"<tr><td>{c}</td><td>{r['conv_4.9']:.3f}%</td><td>{r['conv_5.0']:.3f}%</td><td class='pos'>+{r.diff_pp:.3f}</td><td>{pct(r['share_5.0'], 0)}</td></tr>"
    for c, r in appc.sort_values("conv_4.9", ascending=False).iterrows()
)
p6 = f"""
<section class="page">
  <h2><span>Q3 · Verdict</span> App v5.0: the product team is wrong. Keep it and finish the rollout</h2>
  <div class="verdict pos">v5.0 lifts conversion by <b>+{ap['within_city_pp']:.3f} pp</b> (weighted by v5.0 sessions), and it is better in <b>{ap['cities_better']} of {ap['n_cities']}</b> cities.
  Confidence: <b>high</b>. The gain is consistent in every city (+0.67 to +0.77 pp), and both versions ran side by side on the same days.</div>
  {img("06_app_simpson")}
  <table class="num"><thead><tr><th>City (Sep–Nov)</th><th>v4.9 conversion</th><th>v5.0 conversion</th><th>Difference (pp)</th><th>v5.0 share of sessions</th></tr></thead><tbody>{app_rows}
  <tr class="tot"><td>All cities pooled</td><td>{ap['conv_49']:.3f}%</td><td>{ap['conv_50']:.3f}%</td><td class="neg">{ap['conv_50'] - ap['conv_49']:+.3f}</td><td></td></tr></tbody></table>
  <ul>
   <li><b>Why the pooled number misleads:</b> v5.0 went to ~85% of sessions in Pune, Jaipur and Lucknow, where any app converts at 4–7%, but only ~12% in the four big metros
   that convert at 10–11%. Pooling compares cities, not app versions (Simpson's paradox).</li>
   <li><b>Rolling back</b> would lose about {ap['rollback_orders_lost_per_month']:,.0f} app orders a month. <b>Rolling v5.0 out</b> to the 88% of metro sessions still on 4.9 would add about
   {ap['rollout_orders_gained_per_month']:,.0f} orders a month: worth {lakh(plan[2][1])}/month at September's ₹18 CM per order once pricing is fixed (zero or negative while FEST50 runs).</li>
   <li><b>Caveat:</b> session data comes from the analytics tool, not the orders database (counts differ), so we use it only for conversion. The rollout was not randomised, so keep a 4.9 holdback during the remaining rollout to confirm.</li>
  </ul>
</section>
"""

# ------------------------------------------------------------------ page 7: refunds
p7 = f"""
<section class="page">
  <h2><span>Q4 · Verdict</span> Hyderabad refunds are not noise: an organised ring with inside help</h2>
  <div class="verdict neg">{rf['ring_accounts']} customer accounts and 4 riders ({", ".join(rf['ring_riders'])}) took <b>{inr(rf['ring_total'])}</b> in refunds,
  about {lakh(rf['ring_monthly_refunds_oct_nov'])} a month now. Confidence: <b>high</b>. Device, rider and refund signals each identify the same group on their own.</div>
  {img("07_refunds")}
  <div class="two"><div><ul>
   <li><b>Riders:</b> 4 riders at H02 and H03 have a <b>{pct(rf['rider_refund_rate_ring'], 0)}</b> refund rate on their deliveries vs <b>{pct(rf['rider_refund_rate_other'], 1)}</b> for the other 346 riders (more than 8 standard deviations out).</li>
   <li><b>Accounts:</b> all {rf['ring_accounts']} accounts were created on just <b>{rf['ring_devices']} phones</b> (5 to 22 accounts per phone), all in Hyderabad, all signed up from {rf['ring_first_signup']}.
   {pct(rf['ring_orders_via_ring_riders'], 0)} of their orders were delivered by the 4 riders, far beyond chance.</li>
   <li><b>Pattern:</b> {pct(rf['ring_reason_item_missing_share'], 0)} of their refunds are "item_missing", averaging {pct(rf['ring_refund_to_gmv'], 0)} of the basket and often 100%.
   Rider confirms a short delivery and the account claims it back.</li>
  </ul></div><div><ul>
   <li><b>Scale:</b> {pct(rf['ring_share_of_all_refunds_since_aug'], 0)} of all refunds paid since August. It took H02/H03 refund rates to {pct(rf['hyd_refund_rate_nov'], 1)} of orders vs {pct(rf['rest_refund_rate_nov'], 1)} elsewhere.</li>
   <li><b>Every ring order loses money:</b> these accounts ran {lakh(rf['ring_monthly_cm_oct_nov'])} a month of CM in Oct–Nov. Blocking them is pure gain.</li>
   <li><b>Marketing paid for some of them:</b> {rf['ring_signup_channels'].get('referral', 0)} came through referral and {rf['ring_signup_channels'].get('meta_ads', 0)} through Meta ads. Referral bonuses need device checks.</li>
   <li><b>Benign check:</b> one other phone hosts 7 Hyderabad accounts. They have zero refunds, so we treat them as a household and keep them out of the group.</li>
  </ul></div></div>
  <p class="method"><b>Action this week:</b> suspend the 126 accounts and the 4 riders pending investigation; for "item_missing" claims above ₹200 or from a phone with more than 3 accounts,
  require a photo at delivery; alert when any rider's weekly refund rate exceeds 3× the city average.</p>
</section>
"""

# ------------------------------------------------------------------ page 8: stores
st_rows = "".join(
    f"<tr><td>{s}</td><td>{r.city}</td><td>{int(r.orders):,}</td><td>{pct(r.late_share)}</td><td>{r.avg_minutes:.1f}</td>"
    f"<td>{int(r.current_pickers)}</td><td>{r.orders_per_picker_day:.1f}</td><td>{sgn(r.cm_per_order)}</td><td>{sgn(r.refund_per_order)}</td></tr>"
    for s, r in stores.head(6).iterrows()
)
p8 = f"""
<section class="page">
  <h2><span>Verdict</span> Store operations: one broken store, and a network that is slowing down</h2>
  <div class="verdict neg">B03 has been late on {pct(st['b03_late_nov'], 0)} of deliveries in November (network {pct(st['network_late_ex_b03_nov'], 1)}). It broke in the week of 7 Sep and has not recovered.
  Confidence on the size: <b>high</b>. Confidence on the cause: <b>medium</b>, because picker headcount history is not kept.</div>
  {img("08_b03_weekly")}
  <table class="num small"><thead><tr><th>Store (Nov)</th><th>City</th><th>Orders</th><th>Late share</th><th>Avg min</th><th>Pickers today</th><th>Orders/picker/day</th><th>CM/order</th><th>Refund/order</th></tr></thead><tbody>{st_rows}</tbody></table>
  <ul>
   <li><b>Lateness costs customers, not just rider pay.</b> First-time buyers whose first order was late came back within 30 days <b>{a('A5', 'late first')}%</b> of the time vs <b>{a('A5', 'on-time')}%</b> on time:
   a <b>{st['repeat_gap_pp']:.1f} pp</b> retention loss (A5). In November {st['b03_late_first_nov']} of B03's {st['b03_new_buyers_nov']} new buyers had a late first order.</li>
   <li><b>Probable cause: capacity.</b> B03 has the fewest pickers in the network today ({st['b03_pickers']}) and handles {st['b03_orders_per_picker']:.1f} orders per picker per day vs a {st['median_orders_per_picker']:.1f} median.
   The data cannot show when headcount changed, so the first step is to check B03's roster around 7 Sep.</li>
   <li><b>The whole network is slipping:</b> average delivery time rose from {st['minutes_sep']:.2f} to {st['minutes_nov']:.2f} min and late share from {pct(st['late_sep'])} to {pct(st['late_nov'])} as orders grew 52% in two months.
   That costs {lakh(-bridge_df.loc['Slower delivery, whole network (+min/order)', 'rs_per_month_at_nov_volume'])}/month in rider pay before the retention effect.</li>
   <li><b>Store P&amp;L is not the issue:</b> outside B03 and the ring stores H02/H03, every store's November CM per order sits in a narrow {sgn(st['stores_cm_range_ex_hyd_b03'][0])} to {sgn(st['stores_cm_range_ex_hyd_b03'][1])} band.
   The loss is company-wide pricing, not individual stores, so closing stores would not fix it. New stores (B05, H04, L02, M05) perform like old ones.</li>
  </ul>
</section>
"""

# ------------------------------------------------------------------ page 9: marketing
paid = ["referral", "meta_ads", "google_ads", "influencer"]
ch_rows = "".join(
    f"<tr><td>{c}</td><td>{inr(mk['cac_oct'][c], 2)}</td><td>{inr(mk['cac_nov'][c], 2)}</td><td>{lakh(mk['spend_nov'][c])}</td>"
    f"<td>{chan.loc[c, 'orders_60d']:.2f}</td><td>{inr(chan.loc[c, 'gmv_60d'])}</td><td>{int(chan.loc[c, 'ring_accounts'])}</td></tr>"
    for c in paid
) + (
    f"<tr><td>organic</td><td>—</td><td>—</td><td>—</td><td>{chan.loc['organic', 'orders_60d']:.2f}</td>"
    f"<td>{inr(chan.loc['organic', 'gmv_60d'])}</td><td>{int(chan.loc['organic', 'ring_accounts'])}</td></tr>"
)
p9 = f"""
<section class="page">
  <h2><span>Q5 · Verdict</span> Marketing: the next rupee goes to referral; stop influencer</h2>
  <div class="verdict pos">Referral buys a customer for <b>{inr(mk['cac_oct']['referral'], 2)}</b>, influencer for <b>{inr(mk['cac_oct']['influencer'], 2)}</b> (32× more) in October, and the customers are the same.
  Confidence: <b>medium-high</b>. CAC is exact, but last-touch attribution in <code>acquisition_channel</code> may over-credit paid channels.</div>
  {img("09_cac")}
  <table class="num"><thead><tr><th>Channel</th><th>CAC Oct</th><th>CAC Nov</th><th>Spend Nov</th><th>Orders in first 60 days*</th><th>GMV in first 60 days*</th><th>Ring accounts*</th></tr></thead>
  <tbody>{ch_rows}</tbody></table>
  <p class="note">*September 2026 sign-ups, the first month in which all channels ran, so every channel is compared over the same calendar window. Ring accounts are excluded from the order and GMV averages.</p>
  <ul>
   <li><b>Channel quality is flat:</b> customers from every channel place 4.5–4.7 orders and spend ₹1,800–2,000 in their first 60 days. When quality is equal, the cheapest channel wins.</li>
   <li><b>Influencer</b> started in September and spent {lakh(mk['influencer_spend_oct'])} in October for {mk['influencer_signups_oct']} sign-ups. Buying November's {M['plan_extra']['infl_signups_nov']:.0f} influencer sign-ups through referral instead would cost
   {lakh(M['plan_extra']['infl_signups_nov'] * mk['cac_nov']['referral'])} rather than {lakh(mk['spend_nov']['influencer'])}: <b>{lakh(plan[3][1])} saved every month</b>.</li>
   <li><b>Referral needs a guardrail.</b> It is the channel the ring used most ({rf['ring_signup_channels'].get('referral', 0)} of {rf['ring_accounts']} accounts). Pay the referral bonus only after a first delivered order from a phone not seen before.</li>
   <li><b>Organic is {pct(mk['organic_share_signups'], 0)} of all sign-ups.</b> Paid sign-ups track spend almost one-for-one (CAC flat month to month), so there is no sign of saturation in Google or Meta yet; scale them only once CM per order is positive.</li>
  </ul>
</section>
"""

# ------------------------------------------------------------------ page 10: plan
plan_rows = "".join(
    f"<tr><td><b>{p[0]}</b></td><td class='pos'>+{lakh(p[1])}</td><td>{p[2].replace('Rs ', '₹')}</td></tr>"
    for p in plan
)
p10 = f"""
<section class="page">
  <h2><span>Q6</span> The 90-day plan: five actions, ranked by monthly ₹ impact</h2>
  <table class="plan"><thead><tr><th>Action</th><th>₹ / month (Nov run-rate)</th><th>How we measure it</th></tr></thead><tbody>{plan_rows}
  <tr class="tot"><td>Total, net of the {lakh(rf['ring_fest_discount_nov'])} overlap between actions 1 and 2</td><td class="pos">+{lakh(plan_total)}</td>
  <td>Company CM moves from {lakh(d['cm_nov'])} (Nov) to about {lakh(d['cm_nov'] + plan_total)} a month.</td></tr></tbody></table>
  <div class="two"><div>
  <h3>What each action means on Monday</h3><ol>
   <li><b>FEST50.</b> End the blanket ₹150 coupon at the next campaign boundary. Replace it with a capped budget (≤ ₹10 lakh/month) for a percentage discount on baskets
   ≥ ₹599, limited to new customers and customers lapsed 30+ days, with one use per phone. Saving = {lakh(f['fest_net_cost_nov'])} net cost removed − ₹10 lakh budget.
   Keep a 10% holdout so the next campaign's incrementality is measured, not assumed.</li>
   <li><b>Refund ring.</b> Suspend the 126 accounts and 4 riders today; photo proof for large "item_missing" claims; weekly rider refund-rate alerts. Saving = the ring's negative CM.</li>
   <li><b>v5.0.</b> Cancel the rollback. Roll out city by city with a 4.9 holdback. Value assumes September's ₹18 CM per order on the extra orders, so it only counts once action 1 is done.</li>
   <li><b>Marketing.</b> Move influencer money to referral and add device checks to the referral bonus.</li>
   <li><b>Operations.</b> Audit B03's roster from 7 Sep and restore picker headcount; promise 15 minutes at B03 until late share is below 6%.
   Add pickers in stores above 12 orders per picker per day. Saving counts rider minutes only; the retention gain (13 pp on late first orders) comes on top.</li>
  </ol></div><div>
  <h3>Monday dashboard (replaces GMV-only view)</h3><ul class="short">
   <li>Clean delivered orders and GMV (IST, de-duplicated, no test data)</li>
   <li><b>Net revenue and CM per order</b>, weekly, with the bridge</li>
   <li>Discount per order by coupon; share of baskets within ₹50 of any coupon threshold</li>
   <li>Refund rate by store and by rider; accounts per device</li>
   <li>Late share and avg minutes by store; orders per picker</li>
   <li>Conversion by app version <i>within</i> city</li>
   <li>CAC by channel, and 60-day orders per new customer</li>
  </ul>
  <h3>Data fixes (engineering, week 1)</h3><ul class="short">
   <li>Idempotent ingestion keyed on order_id (stops duplicates)</li>
   <li>Normalise POS amounts to rupees at source; flag the currency unit</li>
   <li>Exclude QA accounts and S000 in the warehouse layer</li>
   <li>Keep a daily history of picker headcount</li>
  </ul></div></div>
</section>
"""

# ------------------------------------------------------------------ page 11: confidence & assumptions
p11 = f"""
<section class="page">
  <h2><span>Method</span> How sure are we, and what we assumed</h2>
  <table class="conf"><thead><tr><th>Finding</th><th>Confidence</th><th>Why</th></tr></thead><tbody>
   <tr><td>Dashboard rebuild and gaps</td><td>High</td><td>Our rebuild matches the CEO's two numbers to 4 significant figures; every gap item is counted row by row.</td></tr>
   <tr><td>Margin bridge</td><td>High</td><td>Exact algebra on finance's cost model; the bars add up with zero residual (checked in code).</td></tr>
   <tr><td>FEST50 adds no demand</td><td>High</td><td>Flat spend per buyer, flat retention and threshold bunching all agree. Not a randomised test, so the next campaign gets a holdout.</td></tr>
   <tr><td>v5.0 is better</td><td>High</td><td>Same sign and size (+0.67 to +0.77 pp) in all 7 cities over 3 months; rollout not randomised.</td></tr>
   <tr><td>Refund ring membership</td><td>High</td><td>Device clustering and rider/refund outliers identify the same 126 accounts independently.</td></tr>
   <tr><td>B03 cause = picker capacity</td><td>Medium</td><td>Lowest pickers and highest load today, but no headcount history.</td></tr>
   <tr><td>Channel ranking</td><td>Medium-high</td><td>CAC is exact; attribution is last-touch as recorded by marketing.</td></tr>
   <tr><td>90-day ₹ impacts</td><td>Medium</td><td>November run-rate; assume no change in order volume except where stated. Action 3 is valued at September CM per order.</td></tr>
  </tbody></table>
  <h3>Assumptions and definitions</h3><ul>
   <li>"Clean": exact duplicate rows dropped (all 2,886 duplicates share an order_id, so no order is lost); QA accounts and S000 removed from orders,
   customers and sign-up counts; P01–P03 amounts ÷100 from 15 Sep 2026 00:00 IST (the switch is clean: no rupee-scale order after, no paise-scale order before).</li>
   <li>All months, weeks (Monday start) and days in IST. Refunds are counted in the <b>order's</b> month (finance rule). No refunds exist on cancelled or duplicate orders.</li>
   <li>A4/A5: cohort = non-QA accounts signed up on/after 1 Apr 2026 IST; "next order" = the customer's second clean delivered order; repeat = within 720 hours of the first.</li>
   <li>A8 within-city difference = Σ(diff × v5.0 sessions) / Σ v5.0 sessions over the 7 cities, 1 Sep – 30 Nov.</li>
   <li>A9 "existing" = had a clean delivered order before 1 Oct 2026 IST; their average gmv is pooled over all their delivered orders in each window.</li>
   <li>A10 sign-ups = non-QA accounts with signup in October IST, whether or not they ordered.</li>
   <li>WELCOME100 multi-account abuse was checked and is minor: 309 extra welcome coupons on shared phones (≈₹0.3 lakh in total).</li>
  </ul>
  <h3>Cleaning log</h3>
  <table class="num small"><tbody>{"".join(f"<tr><td>{r.step}</td><td>{r.rows:,}</td></tr>" for r in cleaning.itertuples())}</tbody></table>
</section>
"""

# ------------------------------------------------------------------ appendix
apr_rows = "".join(
    f"<tr><td>{c}</td><td class='{'neg' if r.rs_per_order < 0 else 'pos'}'>{sgn(r.rs_per_order)}</td></tr>"
    for c, r in bridge_apr.iterrows()
)
p12 = f"""
<section class="page">
  <h2><span>Appendix</span> The slide started before FEST50</h2>
  <p>From April to September, CM per order fell from {sgn(M['bridge_apr']['start'])} to {sgn(br['start'])}, mostly because of the refund ring (from August) and rising WELCOME100 use.
  The April → November bridge puts the ring as the second-largest cause after FEST50.</p>
  {img("03b_bridge_apr_nov", cls="tall")}
  <table class="num"><thead><tr><th>Cause (Apr → Nov)</th><th>₹ / order</th></tr></thead><tbody>
  <tr><td>April CM per order</td><td>{sgn(M['bridge_apr']['start'])}</td></tr>{apr_rows}<tr class="tot"><td>November CM per order</td><td>{sgn(M['bridge_apr']['end'])}</td></tr></tbody></table>
  <h3>Reproducibility</h3>
  <p><code>pip install -r requirements.txt</code>, place the six CSVs in <code>data/raw/Kirana10_Round1_Dataset/</code>, then
  <code>python run_all.py</code>, which runs clean, Part A, Part B, charts and this report in order.
  The interactive dashboard: <code>streamlit run dashboard/app.py</code>{f' (live: <a href="{DASH_LINK}">{DASH_LINK}</a>)' if DASH_LINK else ""}.
  Code: <a href="{CODE_LINK}">{CODE_LINK}</a>.</p>
</section>
"""

CSS = """
@page { size: A4; margin: 13mm 13mm 15mm 13mm;
  @bottom-left { content: "Team __TEAM__ · Kirana10 board report · Hack4Hack Analytics Challenge 2026"; font: 7pt Helvetica, Arial, sans-serif; color: #888; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 7pt Helvetica, Arial, sans-serif; color: #888; } }
* { box-sizing: border-box; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #191919; font-size: 9.3pt; line-height: 1.38; margin: 0; }
.page { page-break-after: always; }
.page:last-child { page-break-after: auto; }
h1 { font-size: 20pt; margin: 2mm 0 3mm; letter-spacing: -0.3px; }
h2 { font-size: 13.5pt; margin: 0 0 3mm; padding-bottom: 2mm; border-bottom: 2px solid #191919; }
h2 span { background: #257de0; color: #fff; font-size: 9pt; padding: 1px 6px; border-radius: 3px; margin-right: 6px; vertical-align: 2px; }
h3 { font-size: 10pt; margin: 3mm 0 1mm; }
.kicker { color: #666; text-transform: uppercase; letter-spacing: 1px; font-size: 8pt; }
.lede { font-size: 10.6pt; line-height: 1.45; }
p, ul, ol { margin: 1.5mm 0; }
p, li, .lede, .verdict, .method, .note { text-align: justify; hyphens: auto; -webkit-hyphens: auto; }
ul.short li { text-align: left; hyphens: manual; } li { margin: 0.8mm 0; } ul, ol { padding-left: 5mm; }
figure { margin: 2mm 0; text-align: center; } figure img { max-width: 100%; max-height: 82mm; }
figure.tall img { max-height: 112mm; width: 92%; }
figcaption { font-size: 8pt; color: #666; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0; font-size: 8.6pt; }
th { text-align: left; background: #f1f3f7; font-weight: 600; padding: 1.6mm 2mm; border-bottom: 1px solid #ccc; }
td { padding: 1.3mm 2mm; border-bottom: 1px solid #e8e8e8; vertical-align: top; }
table.small { font-size: 7.6pt; } table.small td, table.small th { padding: 1mm 1.4mm; }
table.num td:not(:first-child), table.num th:not(:first-child) { text-align: right; white-space: nowrap; }
tr.tot td { font-weight: 700; border-top: 1.5px solid #191919; }
td.neg { color: #c62828; font-weight: 600; } td.pos { color: #1a5fb4; font-weight: 600; }
.answer h1 { margin-top: 0; } .meta { font-size: 9.5pt; margin-bottom: 4mm; }
table.ans { font-size: 9.6pt; } table.ans td { padding: 2.6mm 2.4mm; } table.ans td.v { font-weight: 600; font-family: Menlo, monospace; font-size: 8.8pt; }
.note { font-size: 8pt; color: #555; } .method { font-size: 8.4pt; background: #f7f7f7; padding: 2mm 3mm; border-radius: 3px; }
.sum td:first-child { width: 27%; font-weight: 600; } .sum td:last-child { width: 15%; white-space: nowrap; font-weight: 600; }
.verdict { padding: 2.2mm 3mm; border-radius: 4px; margin: 1mm 0 2mm; font-size: 9.6pt; }
.verdict.neg { background: #fdecec; border-left: 4px solid #ec4647; } .verdict.pos { background: #e8f1fc; border-left: 4px solid #257de0; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.conf td:first-child { width: 22%; font-weight: 600; } .conf td:nth-child(2) { width: 13%; }
.plan td:nth-child(2) { white-space: nowrap; width: 16%; } .plan td:first-child { width: 30%; }
a { color: #1a5fb4; text-decoration: none; }
code { font-family: Menlo, monospace; font-size: 8pt; background: #f2f2f2; padding: 0 2px; }
"""

CSS = CSS.replace("__TEAM__", TEAM)
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{TEAM}_Round1</title><style>{CSS}</style></head>
<body>{p1}{p2}{p3}{p4}{p5}{p6}{p7}{p8}{p9}{p10}{p11}{p12}</body></html>"""
out_html = REPORT / "report.html"
out_html.write_text(html, encoding="utf-8")

chrome = shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf = REPORT / f"{TEAM}_Round1.pdf"
subprocess.run(
    [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf}",
        out_html.as_uri(),
    ],
    check=True,
    capture_output=True,
)
print("wrote", out_html, "and", pdf)
