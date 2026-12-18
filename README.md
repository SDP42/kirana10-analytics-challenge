# Kirana10: why a fast-growing grocery app loses money on every order

**Hack4Hack Analytics Challenge 2026 · Round 1 · Team Outliers (6EC358)**

| Deliverable | Link |
|---|---|
| Board report (PDF, 12 pages) | [`report/Outliers_Round1.pdf`](report/Outliers_Round1.pdf) · [Google Drive](https://drive.google.com/file/d/1Q_y3VdS1MC2YSHx5bpGGr6yTdKnUDImW/view?usp=sharing) |
| Live interactive dashboard | https://kirana10-outliers.streamlit.app |
| Video walkthrough (4 min) | [Watch on Google Drive](https://drive.google.com/file/d/1r_u91dQIOfomOxM4Z29-Pt0LKShG3lOS/view?usp=sharing) |
| Code (this repository) | https://github.com/SDP42/kirana10-analytics-challenge |
| Deeper documentation | [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) · [`docs/DATA_QUALITY.md`](docs/DATA_QUALITY.md) · [`docs/DASHBOARD.md`](docs/DASHBOARD.md) · [`SUBMISSION.md`](SUBMISSION.md) |

This repository holds everything behind our Round 1 submission: the code that cleans the raw data, the ten answer-sheet numbers (Part A), the analysis behind the board report (Part B), the charts, the PDF and the dashboard. One command rebuilds every number from the raw files.

---

## Contents

1. [The answer in one paragraph](#1-the-answer-in-one-paragraph)
2. [The business problem](#2-the-business-problem)
3. [The data we were given](#3-the-data-we-were-given)
4. [Our approach](#4-our-approach)
5. [Step 1: cleaning the data](#5-step-1-cleaning-the-data)
6. [Step 2: measuring profit per order](#6-step-2-measuring-profit-per-order)
7. [Part A: the ten answers and how each was computed](#7-part-a-the-ten-answers-and-how-each-was-computed)
8. [Part B: the CEO's questions, answered](#8-part-b-the-ceos-questions-answered)
9. [The 90-day plan](#9-the-90-day-plan)
10. [How we checked our own work](#10-how-we-checked-our-own-work)
11. [The dashboard](#11-the-dashboard)
12. [Reproduce everything](#12-reproduce-everything)
13. [Repository layout](#13-repository-layout)
14. [Assumptions and limits](#14-assumptions-and-limits)

---

## 1. The answer in one paragraph

Kirana10's growth is real. On clean data GMV rose **+82%** from April to November 2026, and the BI dashboard overstates November by only 4.7%. But GMV is the wrong scoreboard. Contribution margin (CM) went from **+₹13.6 lakh in April to −₹62.3 lakh in November**, and CM per order fell from **+₹18.13 in September to −₹69.92 in November**.

**93%** of that collapse comes from one decision: the **FEST50** coupon, ₹150 off any basket of ₹299 or more. It created no new demand. Existing customers spent the same each month, but split their baskets into smaller orders just above ₹299 so they could claim the coupon more often.

The data also showed four other problems:

- **App v5.0 is better, not worse.** It converts better in all 7 cities and only looks worse pooled (Simpson's paradox).
- **Hyderabad's refunds are fraud.** 126 accounts on 9 phones, working with 4 riders, took ₹20.6 lakh.
- **Store B03 broke in the week of 7 September.** It has been late on about 69% of deliveries ever since.
- **Influencer marketing costs 32× referral** per sign-up, for customers who behave the same.

Our five-action plan is worth about **₹79 lakh a month**, enough to move November's −₹62.3 lakh CM to roughly **+₹16 lakh**.

---

## 2. The business problem

Kirana10 is a 10-minute grocery delivery company. It runs 25 dark stores across 7 Indian cities: Bengaluru, Mumbai, Delhi, Hyderabad, Pune, Jaipur and Lucknow.

The CEO's dashboard shows GMV rising from ₹2.04 Cr in April to ₹3.70 Cr in November 2026. The CFO says the company loses money on every order. Ahead of the board meeting, the CEO asks:

| # | CEO question | Where we answer it |
|---|---|---|
| Q1 | How much of the growth is real? Can I trust the dashboard? | Report p.3 · [§8.1](#81-q1-can-we-trust-the-dashboard) |
| Q2 | Why did contribution margin per order collapse between September and November? | Report p.4 · [§8.2](#82-q2-why-did-cm-per-order-collapse) |
| — | Is the FEST50 festive coupon worth it? | Report p.5 · [§8.3](#83-fest50-a-coupon-that-split-baskets) |
| Q3 | Product says app v5.0 hurts conversion and wants to roll it back. Are they right? | Report p.6 · [§8.4](#84-q3-is-app-v50-hurting-conversion) |
| Q4 | Hyderabad's refunds are up. Ops says it is "just noise". Is it? | Report p.7 · [§8.5](#85-q4-are-hyderabad-refunds-just-noise) |
| — | Which stores are failing, and why? | Report p.8 · [§8.6](#86-store-operations-b03-and-a-slowing-network) |
| Q5 | Where should the next marketing rupee go? | Report p.9 · [§8.7](#87-q5-where-should-the-next-marketing-rupee-go) |
| Q6 | What should we do in the next 90 days? | Report p.10 · [§9](#9-the-90-day-plan) |

The brief asks for one PDF named `TeamName_Round1.pdf`, containing two parts:

- **Part A:** a one-page answer sheet with ten exact numeric answers (A1–A10).
- **Part B:** a board report of at most 12 pages. It must include:
  - a rebuilt dashboard, with the gap explained in rupees;
  - a margin bridge whose bars add up;
  - verdicts, each with a number and a confidence statement;
  - a 90-day plan of 3–5 ranked actions, each with its monthly rupee impact and how it will be measured.

It also asks for reproducible code. An interactive dashboard is an optional bonus.

---

## 3. The data we were given

The brief supplies six CSV files covering 1 April to 30 November 2026. The competition rules forbid redistributing them, so they are **not in this repository** (`data/` is gitignored). Only aggregated outputs are committed.

| File | Grain | Rows | Key columns used |
|---|---|--:|---|
| `orders.csv` | one row per order (with defects, see §5) | 498,666 | order_id, customer_id, store_id, order_ts_utc, gmv, discount, delivery_fee, coupon_code, promised / delivered minutes, rider_id, payment_method, status |
| `customers.csv` | one row per account | 83,091 | customer_id, signup_ts_utc, city, acquisition_channel, device_id |
| `refunds.csv` | one row per refund | 16,761 | order_id, amount_inr, reason |
| `stores.csv` | one row per store | 26 (25 real + lab store S000) | store_id, city, open_date, current_pickers |
| `marketing_spend.csv` | channel × day | 5,761 | date_ist, channel, spend_inr |
| `app_sessions_daily.csv` | city × app version × day | 2,169 | date_ist, city, app_version, sessions, orders_placed |

Finance's cost model, as stated in the brief:

| Line | Rule |
|---|---|
| Net revenue | GMV − discount + delivery fee |
| Cost of goods | 76% of GMV, so gross margin is 24% of GMV |
| Rider payout | ₹32 + ₹1.50 × delivered minutes |
| Packaging | ₹6 per order |
| Payment gateway | 1.8% of net revenue, **UPI and card orders only** (cash on delivery pays none) |
| Refunds | full refund amount, charged to the order |
| Late delivery | delivered minutes > promised minutes + 5 |

---

## 4. Our approach

We worked in five phases. Each phase is one script, and each script reads only what the previous one wrote.

```
raw CSVs ──► clean.py ──► part_a.py ──► part_b.py ──► charts.py ──► build_report.py ──► Outliers_Round1.pdf
               │                           │
               │                           └──► dashboard aggregates ──► dashboard/app.py (Streamlit)
               └──► data/clean/*.pkl (not committed)
```

Four principles guided the work:

1. **Find every data defect before computing anything.** Dirty data gives wrong answers that look just as confident as right ones. We audited every column first (§5 and [`docs/DATA_QUALITY.md`](docs/DATA_QUALITY.md)).
2. **Reproduce the CEO's dashboard exactly before criticising it.** Rebuilding ₹2.040 Cr and ₹3.702 Cr to the rupee means every gap we report is explained, not guessed.
3. **Make every decomposition exact.** The margin bridge has zero residual by construction, and the code asserts it. Nothing is left as "other" or "unexplained".
4. **Test each claim against the obvious counter-explanation:**
   - FEST50 against "it brought new customers";
   - v5.0 against city mix;
   - the refund ring against "a busy household";
   - B03 against "a bad week".

---

## 5. Step 1: cleaning the data

For each issue below we found it in the data, sized it in rupees, and fixed it in [`src/clean.py`](src/clean.py). The log with counts is [`outputs/tables/cleaning_log.csv`](outputs/tables/cleaning_log.csv); the detailed write-up is [`docs/DATA_QUALITY.md`](docs/DATA_QUALITY.md).

| # | Issue | How we found it | Size | Fix |
|---|---|---|---|---|
| 1 | **Ingestion-retry duplicates** | Rows identical in every column, including order_id and timestamp | 2,886 rows · ₹12.1 lakh GMV over 8 months | `drop_duplicates()` on the full row |
| 2 | **Test orders** | `QA*` customer IDs and lab store `S000`. 758 QA orders were at *real* stores, so filtering S000 alone is not enough | 2,532 rows · ₹11.0 lakh GMV | Removed from orders, customers and sign-up counts |
| 3 | **Pune POS records money in paise** | At P01–P03, at exactly 15 Sep 2026 00:00 IST, median GMV jumps from ₹389 to 34,580 (~89×; FEST50 also shrank baskets). The largest order before is 2,865.5 and the smallest after is 6,491, so the ranges never overlap | 21,321 rows. Unfixed, November GMV reads ₹39.9 Cr, 11× reality | `gmv`, `discount`, `delivery_fee` ÷ 100 from that moment, at those three stores only |
| 4 | **Timestamps in UTC** | Every `*_ts_utc` column. Orders after 18:30 UTC on a month's last day belong to the next IST month | Up to ₹5 lakh moves across a month boundary | Converted to IST before any day, week or month logic; weeks start Monday |
| 5 | **Cancelled orders counted as sales** | `status` column | ₹81 lakh GMV over 8 months, the largest gap | Kept for reconciliation; excluded from all sales, CM and customer metrics |
| 6 | **Refunds live in a separate system** | One row per refunded order, often paid after the order, sometimes in the next month | 16,761 refunds | Joined per order and counted in the *order's* month, not the refund's |
| 7 | **Orders time-stamped before sign-up** | 6,476 orders are up to 22 hours earlier than the account's `signup_ts` | No effect on any metric | Documented only (see `docs/DATA_QUALITY.md`) |

The cleaning steps must run in this order:

1. de-duplicate;
2. convert to IST;
3. fix paise (the 15 Sep switch happens at an IST moment);
4. flag test data;
5. compute CM.

| Step | Rows |
|---|--:|
| Raw order rows | 498,666 |
| − exact duplicates | 2,886 |
| − test rows (QA account or S000) | 2,532 |
| = clean orders, all statuses | 493,248 |
| of which **delivered** (the base for every sales metric) | **473,660** |

---

## 6. Step 2: measuring profit per order

For each delivered order:

```
net_revenue = gmv − discount + delivery_fee
gateway     = 0.018 × net_revenue      if payment_method in {UPI, card}, else 0
CM          = net_revenue − 0.76·gmv − (32 + 1.5·delivered_minutes) − 6 − gateway − refunds
```

What an average order looked like, month by month (₹ per delivered order, from [`cm_components_by_month.csv`](outputs/tables/cm_components_by_month.csv)):

| ₹ per order | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| GMV | 426.07 | 425.75 | 423.95 | 426.20 | 428.55 | 430.54 | 391.80 | 396.10 |
| Gross margin (24% of GMV) | 102.26 | 102.18 | 101.75 | 102.29 | 102.85 | 103.33 | 94.03 | 95.06 |
| − Discount | 12.14 | 13.71 | 14.79 | 15.30 | 15.67 | 15.69 | **98.64** | **96.91** |
| + Delivery fee | 2.40 | 2.47 | 2.44 | 2.45 | 2.47 | 2.43 | 1.82 | 1.94 |
| − Rider payout | 47.43 | 47.45 | 47.45 | 48.30 | 47.48 | 47.80 | 49.30 | 49.24 |
| − Packaging | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| − Gateway | 6.17 | 6.13 | 6.10 | 6.11 | 6.14 | 6.20 | 4.39 | 4.48 |
| − Refunds | 3.13 | 3.06 | 3.23 | 3.33 | 6.85 | 11.95 | 11.72 | 10.29 |
| **= CM per order** | **29.78** | **28.29** | **26.62** | **25.71** | **23.19** | **18.13** | **−74.19** | **−69.92** |

Two things stand out before any modelling:

- **Discounts jumped when FEST50 launched.** Discount per order went from ₹16 to ₹97 in October.
- **CM was already sliding before FEST50.** It fell from ₹29.78 to ₹18.13, mostly because refunds rose from ₹3 to ₹12 per order from August. That is the Hyderabad ring (§8.5).

---

## 7. Part A: the ten answers and how each was computed

[`src/part_a.py`](src/part_a.py) produces all ten answers and writes them to [`outputs/tables/part_a_answers.csv`](outputs/tables/part_a_answers.csv). [`tests/test_pipeline.py`](tests/test_pipeline.py) pins them. We also recomputed them **independently in SQL** (SQLite, sharing no code with `src/`), and every value matched.

| Q | Question (short) | Answer | How it was computed |
|---|---|---|---|
| **A1** | Clean delivered orders, Apr–Nov | **473,660** | §5 cleaning, then `status == delivered`, IST order date 1 Apr–30 Nov |
| **A2** | October 2026 net revenue | **₹24,441,777** | Σ(gmv − discount + delivery_fee) over clean delivered orders in IST October |
| **A3** | CM per order, Sep and Nov 2026 | **₹18.13 · −₹69.92** | Mean of per-order CM (§6) by IST month |
| **A4** | July first-order cohort: size and 30-day repeat | **7,297 · 71.50%** | Non-QA customers who signed up from 1 Apr and whose *first delivered order* fell in July. Repeat = a second delivered order within 720 hours (30 × 24h) of the first |
| **A5** | 30-day repeat: late vs on-time first order | **58.52% · 71.75%** | Same first-order table, first orders Apr–Aug, split by whether the first order was late (> promised + 5 min) |
| **A6** | Worst store in November, and when it broke | **B03 · week of 2026-09-07** | Highest November late share (68.6%); the first Monday-start week its late share exceeded 25% |
| **A7** | Refund-ring riders, accounts, total refunded | **RD1598, RD6214, RD8567, RD9255 · 126 · ₹2,064,098** | Riders: refund rate more than 5 SD above the median (27–29% vs ~3%; the next rider is at 5.1%). Accounts: refunds over 45% of the basket on those riders' orders. All of them sit on 9 shared phones, and the phone-based and refund-based definitions give the *same* 126 accounts (asserted in code). Total: every refund paid to those accounts |
| **A8** | App conversion v4.9 vs v5.0, Sep–Nov | **10.227% · 7.731% · +0.736 pp · better** | Pooled orders ÷ sessions per version; then the within-city difference (5.0 − 4.9), weighted by v5.0 sessions. It is positive in all 7 cities |
| **A9** | FEST50: share by existing customers; their basket before vs during | **67.31% · ₹432.09 · ₹388.13** | "Existing" = had a delivered order before 1 Oct. Their average GMV per order in Aug–Sep vs Oct–Nov |
| **A10** | October CAC by paid channel | **google ₹224.82 · meta ₹181.06 · referral ₹115.74 · influencer ₹3,711.42 · cheapest: referral · most expensive: influencer** | October spend ÷ October non-QA sign-ups (by IST sign-up month), per channel |

Edge cases we handled deliberately:

- **A4/A5 ties.** Orders are sorted by timestamp, then `order_id`, so same-second orders resolve the same way every run.
- **A4 cohort.** Customers who signed up before April are excluded, because their true first order may predate the data.
- **A7 total.** Includes refunds on every order by those accounts, not only orders delivered by the four riders.
- **A10 test accounts.** QA accounts are removed from sign-ups; counting them would understate CAC.

---

## 8. Part B: the CEO's questions, answered

Every number below comes from [`outputs/tables/`](outputs/tables/), mostly [`metrics.json`](outputs/tables/metrics.json), generated by [`src/part_b.py`](src/part_b.py). The report PDF reads the same files, so the README, the report and the dashboard cannot disagree.

### 8.1 Q1: Can we trust the dashboard?

**What we did.** We rebuilt the CEO's dashboard from the raw orders. Summing *every raw row* in rupees by IST month reproduces it **exactly**: ₹2.040 Cr in April and ₹3.702 Cr in November.

So the dashboard counts duplicates, test orders and cancelled orders as sales. It does handle the Pune paise switch correctly. We then removed each defect in turn:

| IST month | Dashboard GMV (₹ L) | − Duplicates | − Test | − Cancelled | **Clean GMV (₹ L)** | Dashboard orders | **Clean orders** | Net revenue (₹ L) | Total CM (₹ L) |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Apr | 204.0 | 1.3 | 0.6 | 8.0 | **194.2** | 47,886 | **45,572** | 189.7 | 13.6 |
| May | 204.3 | 1.1 | 1.0 | 8.0 | **194.3** | 47,988 | **45,627** | 189.1 | 12.9 |
| Jun | 205.8 | 1.2 | 1.2 | 8.2 | **195.2** | 48,543 | **46,042** | 189.5 | 12.3 |
| Jul | 226.6 | 1.3 | 1.3 | 8.7 | **215.3** | 53,192 | **50,518** | 208.8 | 13.0 |
| Aug | 251.5 | 1.6 | 1.7 | 9.8 | **238.4** | 58,681 | **55,624** | 231.0 | 12.9 |
| Sep | 264.9 | 1.6 | 1.9 | 10.0 | **251.4** | 61,528 | **58,386** | 243.6 | 10.6 |
| Oct | 342.8 | 2.0 | 2.4 | 13.7 | **324.6** | 87,434 | **82,858** | 244.4 | −61.5 |
| Nov | 370.2 | 2.0 | 0.9 | 14.7 | **352.7** | 93,414 | **89,033** | 268.1 | −62.3 |

**Verdict.**

- **The level is slightly high.** November is overstated by ₹17.6 lakh (4.7%), and the eight-month total by ₹1.04 Cr.
- **The growth is real.** Clean orders rose +95% and clean GMV +82%.
- **GMV is the wrong metric.** Net revenue grew only +41%, because November gave away ₹86 lakh in discounts, and CM turned negative.
- **Some of November's GMV is new stores, not growth.** ₹0.45 Cr (13%) came from four stores opened during 2026.
- **Fix:** report clean delivered orders in IST, and show net revenue and CM next to GMV.

### 8.2 Q2: Why did CM per order collapse?

**What we did.** We built an **exact additive margin bridge** from September (₹18.13) to November (−₹69.92). CM per order is the average of finance's line items, so the change in CM equals the sum of the changes in each line's average, with no residual.

We then split three lines by cause:

- **discount:** FEST50 vs other coupons;
- **refunds:** ring accounts vs everyone else;
- **rider minutes:** the network-wide trend vs B03's excess over the network.

The gateway fee is a percentage of net revenue, so each cause also carries the gateway change it triggers. The code asserts the bars sum to the total within 1e-9. Full method: [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md#3-the-exact-margin-bridge).

| Cause (Sep → Nov) | ₹ / order | ₹ / month at Nov volume | Share of the fall |
|---|--:|--:|--:|
| September CM per order | +18.13 | | |
| **FEST50 coupon (₹150 flat)** | **−82.17** | −73.2 lakh | **93%** |
| Other coupons (SAVE30 / WELCOME100) | +2.14 | +1.9 lakh | — |
| Smaller baskets (gross margin on lower GMV) | −7.75 | −6.9 lakh | 9% |
| Delivery / small-cart fees | −0.49 | −0.4 lakh | 1% |
| Slower delivery, whole network | −1.48 | −1.3 lakh | 2% |
| B03 store breakdown (excess minutes) | +0.04 | 0.0 lakh | — |
| Refund-abuse ring (Hyderabad) | +1.37 | +1.2 lakh | — |
| Normal refunds | +0.28 | +0.3 lakh | — |
| **November CM per order** | **−69.92** | **−78.4 lakh vs Sep rate** | 100% |

**Verdict.**

- **FEST50 is the collapse.** A FEST50 order earns **−₹120.51** CM. Even a full-price order now earns −₹10.19, because baskets shrank.
- **Smaller baskets are FEST50's second cost.** Average GMV fell from ₹431 to ₹396 as customers trimmed baskets to the threshold.
- **Refunds help from September to November only because the ring peaked in September–October.** Measured from April instead (second bridge, report appendix), the ring costs **−₹7.32 per order**: the second-biggest cause of the slide before FEST50.

### 8.3 FEST50: a coupon that split baskets

**The question behind the question.** Did ₹1.44 Cr of discount in October–November buy any extra demand?

**What we did.** We took the **mature customer base**: customers whose first order was in April–July, so their buying pattern was established before October. We then tracked them month by month:

| Month | Buyers | Orders / buyer | Spend / buyer (₹) | Basket (₹) |
|---|--:|--:|--:|--:|
| Apr | 18,075 | 2.52 | 1,074 | 426 |
| May | 18,692 | 2.44 | 1,039 | 426 |
| Jun | 19,891 | 2.31 | 981 | 424 |
| Jul | 21,705 | 2.33 | 992 | 426 |
| Aug | 15,587 | 2.43 | 1,039 | 427 |
| Sep | 12,031 | 2.20 | 937 | 425 |
| **Oct (FEST50)** | 9,898 | **2.61** | **982** | **376** |
| **Nov (FEST50)** | 8,145 | **2.48** | **932** | **376** |

Three independent signals agree:

1. **Spend per buyer did not rise.** It was ₹990 a month before FEST50 and ₹960 during it. Orders per buyer rose (2.33 → 2.55) and basket size fell (₹426 → ₹376): the same money, cut into more coupon-eligible orders.
2. **Baskets bunch at the threshold.** **46%** of FEST50 baskets sit between ₹299 and ₹349, against 13% of orders in September.
3. **Retention did not move.** Month-on-month buyer retention was 61.4% on average in Jun–Sep, 61.8% in October and 60.5% in November. The coupon did not bring lapsed customers back.

**Who got the coupon, and what it cost:**

- **Mostly existing customers.** **67.3%** of FEST50 orders went to customers who were already buying (A9).
- **Splitting adds cost on top of the discount.** About 7,121 extra November orders carried the same GMV at September's basket size. Each needs its own rider trip and packaging: ₹3.9 lakh a month.
- **The only plausible upside is small.** Organic sign-ups rose from 3,406 in September to 4,870 a month. Even if FEST50 caused all +1,464 of them, at referral's CAC they are worth ~₹1.7 lakh, against a ₹73.2 lakh monthly cost.

**Verdict (confidence: high):** stop the blanket coupon and replace it with a capped, targeted offer (§9).

### 8.4 Q3: Is app v5.0 hurting conversion?

**The trap.** Pooled across all cities, v5.0 converts at **7.73%** against v4.9's **10.23%**. That looks like a 2.5-point drop.

**What we did.** We compared the two versions *within each city*, on the same days:

| City | Conv v4.9 | Conv v5.0 | Difference | v5.0 share of sessions |
|---|--:|--:|--:|--:|
| Bengaluru | 11.165% | 11.874% | **+0.709 pp** | 12% |
| Mumbai | 10.598% | 11.336% | **+0.738 pp** | 12% |
| Delhi | 10.083% | 10.800% | **+0.717 pp** | 12% |
| Hyderabad | 9.611% | 10.357% | **+0.746 pp** | 12% |
| Pune | 6.078% | 6.852% | **+0.774 pp** | 85% |
| Jaipur | 4.808% | 5.560% | **+0.752 pp** | 85% |
| Lucknow | 4.337% | 5.010% | **+0.673 pp** | 85% |

**Verdict (confidence: high): the product team is wrong.**

- **v5.0 is better in all 7 cities,** by +0.67 to +0.77 pp (+0.736 pp weighted).
- **It looks worse pooled because of where it launched.** It reached ~85% of sessions in the three smallest, lowest-converting cities, and only ~12% in the big metros. This is Simpson's paradox.
- **Rolling back would lose** about 16,540 app orders a month.
- **Finishing the rollout would add** about 29,587 orders a month. Once pricing is fixed, at September's ₹18 CM per order, that is worth ₹5.4 lakh a month.
- **Caveats:** session counts come from the analytics tool, not the orders database, and the rollout was not randomised. We recommend keeping a 4.9 holdback during the remaining rollout.

### 8.5 Q4: Are Hyderabad refunds "just noise"?

**What we did.** We approached it from three independent directions. Each one finds the same group.

- **Riders.** We computed the refund rate on each rider's deliveries. Four riders at stores H02/H03 (RD1598, RD6214, RD8567, RD9255) have a **28%** refund rate, against **3.0%** for the other 346 riders. That is more than 8 standard deviations out; the next-highest rider is at 5.1%.
- **Refunds.** **126 accounts** received refunds above 45% of the basket on those riders' orders.
  - 100% of their refunds are "item_missing", averaging 66% of the basket and often 100%.
  - 84% of all their orders were delivered by the same 4 riders.
- **Devices.** Those 126 accounts sit on just **9 phones**, with 5–22 accounts per phone.
  - All are in Hyderabad, all created from 2026-08-05.
  - Every account on those 9 phones is in the group, so the device and refund definitions match *exactly*.

| Month | Ring refunds (₹) | Other refunds (₹) | Hyderabad refund rate | Rest of network |
|---|--:|--:|--:|--:|
| Jul | 0 | 168,169 | 2.8% | 2.9% |
| Aug | 190,278 | 190,794 | 5.6% | 3.0% |
| Sep | 507,278 | 190,177 | 10.1% | 2.8% |
| Oct | 715,065 | 255,670 | 10.8% | 3.0% |
| Nov | 651,477 | 264,627 | 9.8% | 2.9% |

**Benign check.** One other phone hosts 7 Hyderabad accounts, but they have zero refunds. We treat them as a household and keep them out of the group.

**Verdict (confidence: high): not noise. It is an organised ring with inside help.**

- **Size:** it has taken **₹20,64,098** in total, 69% of all refunds since August, and costs about ₹6.9 lakh of CM a month.
- **Referral paid them too.** 58 of the accounts came through referral, so the referral bonus funded the fraud.
- **Action:**
  - suspend the 126 accounts and the 4 riders pending investigation;
  - require photo proof for large "item_missing" claims;
  - alert when a rider's weekly refund rate exceeds 3× the city average.

### 8.6 Store operations: B03 and a slowing network

**What we did.** We ranked all 25 stores on November late share, delivery minutes, orders per picker, CM and refunds, then traced the worst store week by week.

| Store (Nov) | City | Orders | Late % | Avg min | Pickers | Orders / picker / day | CM / order (₹) |
|---|---|--:|--:|--:|--:|--:|--:|
| **B03** | Bengaluru | 3,102 | **68.6%** | **17.76** | **7** | **14.8** | −74.93 |
| J02 | Jaipur | 2,661 | 6.7% | 11.39 | 12 | 7.4 | −62.29 |
| H04 | Hyderabad | 2,104 | 6.5% | 11.32 | 15 | 4.7 | −58.35 |
| … 22 more stores | | | 5.2–6.1% | 11.1–11.4 | | | −65.51 to −58.35 (excluding the ring stores) |

Findings:

- **B03 broke in the week of 7 September.** Its late share jumped from ~3% to 55% in one week and has not recovered. It has the fewest pickers in the network (7) and the heaviest load: 14.8 orders per picker per day against a 9.0 median. The likely cause is capacity, but picker history is not kept, so our confidence in the cause is *medium*.
- **Lateness costs customers, not just rider pay.** First-time buyers whose first order was late came back within 30 days **58.52%** of the time, against **71.75%** when it was on time (A5): a **13.2 pp** gap. In November, 437 of B03's 630 new buyers had a late first order.
- **The whole network is slipping.** As orders grew 52% in two months, average delivery time rose from 10.53 to 11.49 minutes and late share from 4.9% to 7.9%.
- **Store P&L is not the issue.** Outside B03 and the ring stores H02/H03, every store's November CM per order sits in a narrow band, −₹65.51 to −₹58.35. The loss comes from company-wide pricing, so closing stores would not fix it. The four new stores (B05, H04, L02, M05) perform like the old ones.

### 8.7 Q5: Where should the next marketing rupee go?

**What we did.** We computed CAC per channel per month, then checked whether a cheap channel brings *worse* customers.

To check quality we followed the **September 2026 sign-up cohort** for 60 days. September is the first month in which all channels ran, so every channel is compared over the same calendar window. Ring accounts are excluded.

| Channel | CAC Oct | CAC Nov | Spend Nov | Orders in first 60 days | GMV in first 60 days | Ring accounts |
|---|--:|--:|--:|--:|--:|--:|
| **referral** | **₹115.74** | ₹114.90 | ₹2.4 L | 4.70 | ₹2,000 | 22 |
| meta_ads | ₹181.06 | ₹175.88 | ₹4.2 L | 4.66 | ₹1,875 | 8 |
| google_ads | ₹224.82 | ₹218.78 | ₹6.5 L | 4.56 | ₹1,806 | 0 |
| **influencer** | **₹3,711.42** | ₹1,311.32 | ₹3.6 L | 4.47 | ₹1,806 | 0 |
| organic | — | — | — | 4.69 | ₹1,909 | 17 |

**Verdict (confidence: medium-high).** Customers from every channel behave the same: 4.5–4.7 orders and ₹1,800–2,000 of GMV in their first 60 days. When quality is equal, the cheapest channel wins.

- **Move the next rupee to referral, and stop influencer.** Influencer cost 32× referral per sign-up in October: ₹9.6 lakh for 259 sign-ups. Buying November's 272 influencer sign-ups through referral would cost ₹0.3 lakh instead of ₹3.6 lakh, saving ₹3.3 lakh a month.
- **Give referral a guardrail.** The ring used referral more than any other channel (58 of 126 accounts). Pay the bonus only after a first delivered order from a phone not seen before.
- **Scale Google and Meta later.** Organic brings 40% of sign-ups. Paid sign-ups track spend almost one-for-one, so neither paid channel shows saturation yet, but scale them only once CM per order is positive.

**Limitation:** `acquisition_channel` is last-touch attribution, which may over-credit paid channels.

---

## 9. The 90-day plan

Five actions, ranked by monthly ₹ impact at November run-rate (from [`plan_90d.csv`](outputs/tables/plan_90d.csv)):

| # | Action | ₹ / month | How it is sized | How we measure it |
|---|---|--:|---|---|
| 1 | **Replace blanket FEST50** with a capped, targeted offer: % off baskets ≥ ₹599, for new and lapsed (30+ day) customers, one use per phone, budget ≤ ₹10 lakh/month, 10% holdout | **+₹63.2 L** | November FEST50 net cost of ₹73.2 L (discount net of the gateway fee it saves) − the ₹10 L replacement budget | Discount ₹/order and FEST share weekly; GMV per buyer must hold (~₹950/month); the holdout cell reads true incrementality; CM/order > ₹0 by week 4 |
| 2 | **Shut the Hyderabad refund ring** and add refund controls | **+₹6.9 L** | The ring's average monthly CM in Oct–Nov (−₹6.87 L) | H02/H03 refund rate back to ~3%; item_missing refunds per rider per week; refund ₹ per order |
| 3 | **Finish the v5.0 rollout** to every city (no rollback), with a 4.9 holdback | **+₹5.4 L** | 29,587 extra orders/month × September CM of ₹18.13. Counts only once action 1 restores positive CM | Same-city conversion, 5.0 vs 4.9, daily; orders per session |
| 4 | **Move influencer budget to referral**, with device checks | **+₹3.3 L** | November influencer spend − its 272 sign-ups bought at referral's ₹114.90 CAC | CAC by channel monthly; sign-ups per ₹1 lakh; share of new accounts on an already-seen device |
| 5 | **Fix B03 and add picker capacity** where minutes are rising | **+₹1.6 L** | Rider-minute savings only, at ₹1.50/min: undo the network slowdown (Sep→Nov bridge line) plus B03's excess minutes. The 13 pp retention gain comes on top | B03 weekly late share < 6%; network average back to 10.5 min; 30-day repeat of first-time buyers |
| | **Total**, net of the ₹1.6 L overlap between actions 1 and 2 (FEST50 discount on ring orders) | **+₹78.6 L** | | November CM moves from **−₹62.3 L to about +₹16.4 L a month** |

We also recommend:

- **A new Monday dashboard,** replacing the GMV-only view. It would show:
  - clean orders and GMV;
  - net revenue and CM per order, with the bridge;
  - discount by coupon, and the share of baskets within ₹50 of any threshold;
  - refund rate by store and rider, and accounts per device;
  - late share and orders per picker by store;
  - conversion by app version *within city*;
  - CAC and 60-day value by channel.
- **Four engineering data fixes in week 1:**
  - idempotent ingestion keyed on `order_id`;
  - normalise POS amounts to rupees at source;
  - exclude QA/S000 in the warehouse layer;
  - keep a daily history of picker headcount.

---

## 10. How we checked our own work

| Check | Result |
|---|---|
| Rebuild the CEO's dashboard from raw rows | Matches ₹2.040 Cr (Apr) and ₹3.702 Cr (Nov) exactly |
| Reconciliation: dashboard − duplicates − test − cancelled = clean | Ties for all 8 months (tested) |
| Margin bridges, Sep→Nov and Apr→Nov | Sum to the CM change with zero residual (asserted in code and tested) |
| Dashboard bridge (from aggregates) vs pipeline bridge (order level) | Agree to ~1e-15 |
| Part A recomputed in **SQL (SQLite)**, written separately with no shared code | All ten answers identical |
| Refund ring: device-based vs refund-based definitions | Identical 126 accounts (asserted) |
| Fresh `git clone` of the public repo + raw data + `python run_all.py` | Rebuilds every table; Part A byte-identical; 7/7 tests pass |
| Code style | Formatted with `black`; `ruff` reports no issues (settings in `pyproject.toml`) |

The tests in [`tests/test_pipeline.py`](tests/test_pipeline.py) pin every Part A answer. Any change to the cleaning logic that moves a number fails loudly.

---

## 11. The dashboard

**Live:** https://kirana10-outliers.streamlit.app (source: [`dashboard/app.py`](dashboard/app.py)).

- **Eight tabs that mirror the report,** with filters for city and for any pair of months.
- **The margin bridge is the most useful tab.** It recomputes for any two months and any selection of cities.
- **No raw data is exposed.** The app is built only from aggregated tables.

Tab-by-tab guide: [`docs/DASHBOARD.md`](docs/DASHBOARD.md).

![Dashboard overview: November KPIs and the BI dashboard rebuilt against clean data](docs/images/00_overview.png)

| Margin bridge, Sep → Nov | Margin bridge, Apr → Nov |
|---|---|
| ![Margin bridge Sep to Nov](docs/images/02_margin_bridge_sep_nov.png) | ![Margin bridge Apr to Nov](docs/images/02b_margin_bridge_apr_nov.png) |
| **FEST50: same spend, smaller baskets** | **App v5.0: better in every city** |
| ![FEST50 tab](docs/images/03_fest50.png) | ![App v5.0 tab](docs/images/04_app_v5.png) |
| **Hyderabad refund ring** | **90-day plan** |
| ![Refund ring tab](docs/images/05_refund_ring.png) | ![90-day plan tab](docs/images/08_90_day_plan.png) |

More screenshots, one per tab, are in [`docs/DASHBOARD.md`](docs/DASHBOARD.md#screenshots).

*The free Streamlit tier sleeps after a few idle days; the first visit wakes it in about 30 seconds.*

---

### Video walkthrough

A 4-minute narrated video covers the problem, our approach, all ten Part A answers, every Part B verdict, the 90-day plan, and a tour of every dashboard tab: **[watch it on Google Drive](https://drive.google.com/file/d/1r_u91dQIOfomOxM4Z29-Pt0LKShG3lOS/view?usp=sharing)**.

---

## 12. Reproduce everything

You need Python 3.10+. Google Chrome is needed only to render the PDF.

```bash
git clone https://github.com/SDP42/kirana10-analytics-challenge.git
cd kirana10-analytics-challenge
pip install -r requirements.txt
```

Put the six competition CSVs in `data/raw/Kirana10_Round1_Dataset/` (they are not redistributed here). Then rebuild everything: clean → Part A → Part B → charts → report PDF, in about a minute.

```bash
python run_all.py
```

To skip the PDF, run `python run_all.py --no-report`.

Run the tests:

```bash
pip install pytest && python -m pytest tests -q
```

Start the dashboard locally:

```bash
streamlit run dashboard/app.py
```

To run the steps one at a time instead: `python src/clean.py`, then `src/part_a.py`, `src/part_b.py`, `src/charts.py` and `src/build_report.py`. The environment variables `TEAM_NAME`, `TEAM_CODE`, `CODE_LINK` and `DASH_LINK` override the answer-sheet header.

---

## 13. Repository layout

```
├── README.md                 this file
├── SUBMISSION.md             what to submit, and the brief-to-page checklist
├── docs/
│   ├── METHODOLOGY.md        formulas, definitions, bridge math, ring detection, plan sizing
│   ├── DATA_QUALITY.md       every data defect: evidence, size, treatment
│   └── DASHBOARD.md          tab-by-tab guide to the Streamlit app
├── src/
│   ├── config.py             constants: paths, cost model, paise switch, test-data rules
│   ├── clean.py              load, de-duplicate, IST, paise fix, test flags, CM per order
│   ├── part_a.py             the ten answer-sheet numbers
│   ├── part_b.py             reconciliation, exact bridges, verdict metrics, plan sizing, dashboard aggregates
│   ├── charts.py             static charts for the report (matplotlib)
│   └── build_report.py       HTML + PDF report; every number read from outputs/tables
├── dashboard/app.py          Streamlit dashboard (reads aggregated tables only)
├── run_all.py                one-command rebuild
├── tests/test_pipeline.py    pinned answers and bridge checks (pytest)
├── outputs/tables/           generated tables (CSV, metrics.json)
├── outputs/charts/           generated charts (PNG)
├── report/                   Outliers_Round1.pdf and its HTML source
├── requirements.txt          runtime dependencies (also used by Streamlit Cloud)
└── pyproject.toml            black and ruff settings, dev dependencies
```

---

## 14. Assumptions and limits

- **Cost model:** exactly as finance specified. We added no overheads (rent, salaries), so CM is contribution, not profit.
- **Refunds:** counted in the month of the order, not the month the refund was paid. This ties each refund's cost to the order that caused it.
- **Late:** delivered minutes > promised + 5, as the brief defines it.
- **Picker headcount:** only a current snapshot exists, so the B03 capacity diagnosis is inferred (confidence medium).
- **App sessions:** come from the analytics tool and do not reconcile exactly with the orders database. We use them for conversion only.
- **v5.0 rollout:** not randomised. Comparing within cities on the same days removes the city mix, but we still recommend a holdback.
- **Marketing attribution:** last-touch.
- **Plan impacts:** monthly, at November run-rate, measured one action at a time. The one overlap (ring orders that also used FEST50) is netted out of the total.

---

*Team Outliers · Hack4Hack Analytics Challenge 2026 · Round 1.*
