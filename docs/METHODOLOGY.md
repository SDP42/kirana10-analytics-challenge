# Methodology

This file gives the exact definitions, formulas and tests behind every number in the report. The README explains *what* we found; this file explains *how*, in enough detail to check or reproduce each step by hand. Code references point to [`src/`](../src/).

Notation: **E[x]** is the mean of x over the clean delivered orders of a month. `noncod` is 1 for UPI and card orders and 0 for cash on delivery. GW = 0.018.

---

## Contents

1. [Base tables and definitions](#1-base-tables-and-definitions)
2. [Contribution margin per order](#2-contribution-margin-per-order)
3. [The exact margin bridge](#3-the-exact-margin-bridge)
4. [Dashboard reconciliation](#4-dashboard-reconciliation)
5. [Refund-ring detection](#5-refund-ring-detection)
6. [FEST50 incrementality](#6-fest50-incrementality)
7. [App v5.0 and Simpson's paradox](#7-app-v50-and-simpsons-paradox)
8. [Store diagnosis](#8-store-diagnosis)
9. [Marketing: CAC and channel quality](#9-marketing-cac-and-channel-quality)
10. [Sizing the 90-day plan](#10-sizing-the-90-day-plan)
11. [Validation](#11-validation)

---

## 1. Base tables and definitions

[`src/clean.py`](../src/clean.py) builds these tables (cleaning rules: [`DATA_QUALITY.md`](DATA_QUALITY.md)):

| Table | Contents | Used for |
|---|---|---|
| `orders_all` | de-duplicated, rupee-fixed, IST; **includes** test rows (`is_test`) | dashboard reconciliation only |
| `orders` | `orders_all` without test rows; all statuses | cancelled-order sizing |
| `delivered` | clean delivered orders, with refunds and CM | every sales, margin and customer metric |
| `customers` | accounts with `is_qa` flag and IST sign-up time | cohorts, CAC, ring detection |

Definitions used throughout:

| Term | Definition |
|---|---|
| Month, week, day | IST. Weeks start Monday (`order_week` = the Monday's date) |
| Late | `delivered_minutes > promised_minutes + 5` |
| Net revenue | `gmv − discount + delivery_fee` |
| Existing customer (FEST50) | had a delivered order before 2026-10-01 IST |
| First order | a customer's earliest delivered order, ties broken by `order_id` |
| 30-day repeat | a second delivered order ≤ 720 hours after the first |
| New customer (cohorts) | non-QA account with sign-up on or after 2026-04-01 IST |
| CAC | channel spend in the month ÷ non-QA sign-ups in that IST month from that channel |
| Conversion | `orders_placed ÷ sessions` from `app_sessions_daily.csv` |

---

## 2. Contribution margin per order

```
net_revenue = gmv − discount + delivery_fee
gateway     = GW × net_revenue × noncod
CM          = net_revenue − 0.76·gmv − (32 + 1.5·delivered_minutes) − 6 − gateway − refund_amt
```

`refund_amt` is the total refunded on that order. Constants live in [`src/config.py`](../src/config.py). The **monthly CM per order** (A3) is E[CM] for the month; **total CM** is the sum.

---

## 3. The exact margin bridge

**Goal:** explain the change in CM per order between two months as a sum of named causes, with nothing left over.

**Why it can be exact:** CM is a *linear* function of per-order quantities, so its mean is the same linear function of their means. Expanding the gateway term (GW × noncod × net revenue) gives:

```
E[CM] = 0.24·E[gmv] − GW·E[gmv·noncod]
      − E[discount] + GW·E[discount·noncod]
      + E[fee] − GW·E[fee·noncod]
      − 32 − 1.5·E[minutes] − 6
      − E[refund]
```

Taking the difference between month 1 and month 0 (Δ = month 1 − month 0), every term becomes a Δ of a mean, and the constants (32, 6) drop out. We then split terms by cause using indicator variables. They partition the orders, so the pieces add back exactly:

| Bridge bar | Formula (Δ = month1 − month0) |
|---|---|
| FEST50 coupon | −ΔE[discount·fest] + GW·ΔE[discount·fest·noncod] |
| Other coupons | −ΔE[discount·(1−fest)] + GW·ΔE[discount·(1−fest)·noncod] |
| Smaller baskets | 0.24·ΔE[gmv] − GW·ΔE[gmv·noncod] |
| Delivery / small-cart fees | ΔE[fee] − GW·ΔE[fee·noncod] |
| Slower delivery, network | −1.5·Δ(mean minutes of non-B03 orders) |
| B03 breakdown | −1.5·Δ(share_B03 × (mean_B03 − mean_nonB03)) |
| Refund ring | −ΔE[refund·ring] |
| Normal refunds | −ΔE[refund·(1−ring)] |

How the minutes split works: E[minutes] = mean_nonB03 + share_B03 × (mean_B03 − mean_nonB03). That is an identity, so the two minute bars sum exactly to −1.5·ΔE[minutes].

**Each cause carries its own gateway effect.** A rupee of discount also cuts the 1.8% gateway fee on prepaid orders. For example, FEST50 added ₹83.40 of discount per order from September to November and saved ₹1.23 of gateway fee, so its bar is net of that saving.

**Check:** `part_b.py` asserts `|start + Σ bars − end| < 1e-9` for both bridges (Sep→Nov and Apr→Nov), and `tests/test_pipeline.py` repeats the check. The dashboard recomputes the same bridge from monthly aggregates (sums of each product term per month and city), and it matches the order-level bridge to ~1e-15.

**₹ per month column:** the bar × November delivered orders (89,033). **Share of the fall:** the bar ÷ the total change (−₹88.05), shown only for bars that push CM down.

---

## 4. Dashboard reconciliation

1. **Rebuild the dashboard.** Sum `gmv` over **all** rows of `orders.csv`: before de-duplication, in rupees, test and cancelled rows included, by IST month. This equals the CEO's ₹2.040 Cr (Apr) and ₹3.702 Cr (Nov) exactly, which tells us what the dashboard does.
2. **Peel off each defect in turn:** duplicates (raw − de-duplicated), then test rows, then cancelled orders. Each step is the GMV of the rows it removes, so `dashboard − duplicates − test − cancelled = clean delivered GMV`. The test suite checks this tie for all 8 months.
3. **Report the growth that remains** (clean orders, GMV, net revenue, CM) next to the dashboard figure.

---

## 5. Refund-ring detection

We used three signals, each computed independently. A real ring should show up in all three, and it does.

1. **Riders.** For each rider, compute the share of their delivered orders with any refund. Standardise it as z = (rate − median) / standard deviation. Four riders have z > 5, at 27–29% against ~3% for everyone else. The next rider is at 5.1%, so the cutoff is not sensitive.
2. **Refunds.** Flag customers with a refund above **45% of the basket** on an order delivered by one of those riders. This gives 126 accounts.
3. **Devices.** Take every `device_id` used by those 126 accounts (there are 9), then every account on those 9 devices. The result is exactly the same 126 accounts, and the code asserts the sets are equal.

**Characterising the ring:**

- all accounts are in Hyderabad, all created from 2026-08-05;
- 100% of their refunds are `item_missing`;
- refunds equal 66% of their GMV;
- 84% of their orders were delivered by the 4 riders.

**Benign control:** one other device holds 7 Hyderabad accounts with zero refunds. It fails signal 2, so it is excluded and treated as a household.

**Total (A7):** every refund on any order by the 126 accounts, ₹20,64,098. **Monthly cost:** the ring's own CM in Oct–Nov averages −₹6.87 lakh a month.

---

## 6. FEST50 incrementality

**The question:** did the ₹150 coupon create spending that would not otherwise have happened? We used four tests.

1. **Mature-base spend.** Take customers whose first order was in April–July. Their buying pattern was set before the coupon, and they are not inflated by new sign-ups. Compare monthly spend per buyer, orders per buyer and basket size: Jun–Sep average against Oct–Nov average.
   - Spend per buyer: ₹990 → ₹960, flat.
   - Orders per buyer: 2.33 → 2.55, up.
   - Basket: ₹426 → ₹376, down.
   - The same money was cut into more orders.
2. **Threshold bunching.** The share of baskets with GMV in [₹299, ₹349] was 13.2% of September orders and 45.6% of FEST50 orders. Customers are steering their baskets to the coupon minimum.
3. **Retention.** Month-on-month buyer retention is the share of month t−1 buyers who buy again in month t. It was 61.4% (Jun–Sep average), 61.8% in October and 60.5% in November. The coupon did not reactivate lapsed customers.
4. **Acquisition upper bound.** Organic sign-ups have no spend behind them, so any coupon pull should show there. They rose from 3,406 (Sep) to an average of 4,870 (Oct–Nov), +1,464 a month. Valued generously at referral's CAC (~₹116), that is ~₹1.7 lakh a month, against a ₹73.2 lakh net monthly cost.

**Split-order cost:** this is the number of November orders beyond what November GMV needs at September's average basket:

```
split_orders = orders_Nov − GMV_Nov / basket_Sep ≈ 7,121
```

Each extra order costs a rider trip and packaging (32 + 1.5 × mean minutes + 6), which comes to ₹3.9 lakh a month.

**Existing-customer share (A9):** 67.31% of FEST50 orders came from customers with an order before October. Their basket was ₹432.09 in Aug–Sep and ₹388.13 in Oct–Nov.

---

## 7. App v5.0 and Simpson's paradox

**Pooled comparison (A8):** for September–November, Σ orders_placed ÷ Σ sessions per version gives 10.227% for v4.9 and 7.731% for v5.0.

**Within-city comparison:**

- For each city, compute conversion per version over the same days, then the difference (5.0 − 4.9).
- Weight the city differences by v5.0 sessions, the population the decision affects. The result is **+0.736 pp**, positive in 7 of 7 cities, ranging from +0.673 to +0.774.

**Why the pooled number flips:** v5.0 made up ~85% of sessions in Pune, Jaipur and Lucknow, which convert at 4–7% on any version. It made up only ~12% in the four metros, which convert at 10–11%. Pooling therefore compares city mixes, not app versions.

**Impact sizing (November sessions):**

```
rollback loss  = v5.0 sessions × 0.736 pp ≈ 16,540 orders/month
rollout gain   = v4.9 sessions × 0.736 pp ≈ 29,587 orders/month
```

---

## 8. Store diagnosis

| Metric | Definition |
|---|---|
| Late share | mean of `late` over the store's delivered orders in the month |
| Avg minutes | mean `delivered_minutes` |
| Orders / picker / day | November orders ÷ `current_pickers` ÷ 30 |
| Break week (A6) | first Monday-start week where the store's late share > 25% |
| B03 excess rider cost | (B03 mean minutes − network mean minutes, excluding B03) × ₹1.5 × B03 orders |
| Late-first-order effect (A5) | 30-day repeat rate of new customers, split by whether their first order was late |

---

## 9. Marketing: CAC and channel quality

**CAC** = channel spend in the IST month ÷ non-QA sign-ups that month from that channel. Organic has no spend and so no CAC.

**Quality cohort:** we followed the September 2026 sign-ups (the first month in which all four paid channels ran) for 60 days after each customer's sign-up. We measured orders, GMV and CM, both excluding and including ring accounts. Using one sign-up month puts every channel in the same calendar window, so FEST50 affects all of them equally. An earlier version, which compared each channel over its own sign-up months, was distorted: influencer only started in September, so its 60-day window fell entirely inside FEST50 while the other channels' did not.

**Switch saving (action 4):** November influencer spend − (November influencer sign-ups × November referral CAC) = ₹3.57 L − 272 × ₹114.90 ≈ **₹3.3 lakh a month**.

---

## 10. Sizing the 90-day plan

All figures are ₹ per month at November run-rate.

| Action | Formula | Value |
|---|---|--:|
| 1. Replace FEST50 | FEST50 Nov orders × ₹150 × (1 − GW × prepaid share) − ₹10 L replacement budget | ₹63.2 L |
| 2. Stop the ring | −(ring CM, average of Oct and Nov) | ₹6.9 L |
| 3. v5.0 rollout | 29,587 orders × September CM per order (₹18.13) | ₹5.4 L |
| 4. Influencer → referral | see §9 | ₹3.3 L |
| 5. Operations | −(network-slowdown bar × Nov orders) + B03 excess rider cost | ₹1.6 L |
| Overlap | FEST50 discount on ring orders in Nov, counted in both actions 1 and 2 | −₹1.6 L |
| **Total** | | **₹78.6 L** |

**Effect on company CM:** November CM −₹62.3 L + ₹78.6 L ≈ **+₹16.4 L a month**.

**Choices behind the sizing:**

- **Action 3 uses September's CM per order,** not November's negative one. Extra orders only add value once pricing is fixed, so the action is ranked after action 1.
- **Action 5 counts rider minutes only.** The retention gain from on-time first orders (13.2 pp) is real but left out, to stay conservative.
- **Action 1's replacement budget (₹10 L) is a policy choice,** stated openly so the board can change it.

---

## 11. Validation

| Check | Where |
|---|---|
| Dashboard rebuilt to the rupee | `part_b.py`, `tests/test_pipeline.py` |
| Reconciliation ties, all months | `tests/test_pipeline.py` |
| Both bridges sum exactly | asserted in `part_b.py`; tested |
| Dashboard bridge = pipeline bridge | `tests/test_pipeline.py` |
| Ring device set = refund set | asserted in `part_a.py` |
| Part A pinned | `tests/test_pipeline.py` (7 tests) |
| Part A recomputed in SQL, written separately | all 10 answers identical (SQLite; audit run 18 Dec 2026) |
| Fresh clone rebuild | `git clone` + raw data + `python run_all.py` reproduces every table; Part A byte-identical |
