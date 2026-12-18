# Data quality: every defect we found, the evidence, and the treatment

The CEO asked whether the dashboard can be trusted, and that question can't be answered without a full audit of the raw data. This file records what we checked, what we found, how large each problem is in rupees, and exactly how [`src/clean.py`](../src/clean.py) handles it.

Counts are from [`outputs/tables/cleaning_log.csv`](../outputs/tables/cleaning_log.csv) and [`outputs/tables/metrics.json`](../outputs/tables/metrics.json). Unless stated otherwise, rupee amounts are GMV.

---

## Summary

| # | Defect | Rows affected | ₹ impact | Does the CEO dashboard handle it? | Our treatment |
|---|---|--:|--:|---|---|
| 1 | Exact duplicate rows (ingestion retries) | 2,886 | ₹12.1 L over 8 months | No | Drop |
| 2 | Test orders (QA accounts, lab store S000) | 2,532 | ₹11.0 L | No | Drop, plus QA customers removed from sign-ups |
| 3 | Pune POS amounts in paise from 15 Sep | 21,321 | Unfixed, November reads ₹39.9 Cr instead of ₹3.5 Cr | **Yes** | ÷100 on money columns |
| 4 | Timestamps in UTC | all | Up to ₹5 L shifts across month ends | Yes (dashboard uses IST months) | Convert to IST first |
| 5 | Cancelled orders | 19,686 (after dedupe) | ₹81.1 L over 8 months | No | Excluded from sales metrics |
| 6 | Refunds in a separate table, paid later than the order | 16,761 refunds | — | n/a | Join per order, book in the order's month |
| 7 | Orders time-stamped before the customer's sign-up | 6,476 | none on any metric | n/a | Documented; no change needed |

**Net effect on November:** dashboard ₹3.702 Cr → clean ₹3.527 Cr (−₹17.6 L, −4.7%). Of that gap, ₹14.7 L is cancelled orders, ₹2.0 L duplicates and ₹0.9 L test orders.

**Over all 8 months:** ₹1.04 Cr of overstated GMV, made up of ₹81.1 L cancelled orders, ₹12.1 L duplicates and ₹11.0 L test orders.

---

## 1. Duplicate rows from ingestion retries

- **Evidence.** 2,886 rows are identical to another row in *every* column: the same `order_id`, the same timestamp to the second, the same amounts, rider and status. No legitimate business process produces that; it is a pipeline retry that wrote the same record twice.
- **Why not de-duplicate on `order_id` alone?** We checked: after removing full-row duplicates, `order_id` is unique. So both methods give the same result here, and dropping full rows is the more conservative choice because it never discards a genuinely different record.
- **Treatment.** `orders.drop_duplicates()` as the very first step, before any other logic, so later counts (for example, the paise rows) are measured on unique orders.
- **Recommendation to engineering.** Make ingestion idempotent, keyed on `order_id`.

## 2. Test orders

- **Evidence:**
  - customer IDs starting with `QA`;
  - a lab store, `S000`, that appears in `stores.csv` but is not a real dark store;
  - a `TESTFREE` coupon code.
- **The trap.** 758 QA orders were placed at *real* stores. Filtering `store_id != 'S000'` alone leaves those 758 orders in the data, so both rules are needed.
- **Treatment:**
  - An order is test if `customer_id` starts with `QA` **or** `store_id == 'S000'`. That rule removes 2,532 rows.
  - QA accounts are also flagged in `customers` (`is_qa`) and excluded from sign-up counts. This matters for CAC (A10) and for the cohorts (A4/A5).
- **Kept for reconciliation.** `orders_all` keeps these rows with an `is_test` flag, so the dashboard rebuild can show exactly how much they add.

## 3. Pune stores record money in paise from 15 September

- **Evidence (P01, P02, P03 only):**
  - **Median GMV jumps.** Before 15 Sep 2026 00:00 IST it is ₹389; from that moment it is 34,580.
  - **The ranges never overlap.** The largest order before the switch is 2,865.5; the smallest after it is 6,491.
  - **The switch is instantaneous.** It happens at the same moment at all three stores, consistent with a POS software change.
  - **Only the money columns change.** `gmv`, `discount` and `delivery_fee` all move by the same factor; item counts and minutes do not.
- **Why the factor is exactly 100.** The median ratio is ~89× rather than 100× because FEST50 shrank baskets in the same period. Dividing by 100 puts Pune's post-switch baskets in line with the other cities, and the coupon discounts land on the same values as everywhere else: FEST50 ₹149.50–150.00, SAVE30 exactly ₹30, WELCOME100 at most ₹100.
- **Treatment.** Multiply those three columns by 0.01 for P01–P03 where the IST order timestamp is ≥ 2026-09-15 00:00. That covers 21,321 rows after de-duplication.
- **Order matters.** The switch is an IST moment, so timestamps must be converted *before* the fix. Duplicates must be removed first, or the count is wrong (21,427 before de-duplication).
- **Impact if missed.** A naive sum of the raw file shows November GMV of ₹39.9 Cr, 11× reality. The CEO's dashboard handles this correctly; an analyst pulling raw data would not.
- **Recommendation.** Normalise POS amounts to rupees at the source and add a currency-unit field.

## 4. Time zone

- **Evidence.** Every timestamp column is suffixed `_utc`, while the business, the dashboard, marketing spend and app sessions all run on IST dates. IST is UTC+5:30, so an order at 19:00 UTC on 31 October is a 1 November order.
- **Impact.** Up to ₹5 lakh of GMV moves across a month boundary, and weekly metrics (A6) shift by a day for late-evening orders.
- **Treatment.** All timestamps are converted to `Asia/Kolkata` before deriving `*_date`, `*_week` (Monday start) and `*_month` columns.

## 5. Cancelled orders counted as sales

- **Evidence.** `status` takes two values: `delivered` (476,094 rows after de-duplication, before removing test orders) and `cancelled` (19,686). Cancelled orders still carry a GMV, and the dashboard sums them.
- **Impact.** ₹81.1 L over 8 months, the largest single reason the dashboard is too high.
- **Treatment.** Every sales, CM, customer and store metric uses delivered orders only. Cancelled orders stay in `orders`, so the reconciliation can show their size.

## 6. Refunds

- **Evidence.** `refunds.csv` is a separate system keyed by `order_id`, with one row per refunded order (16,761 rows). A refund is often paid after the order, sometimes in the next month.
- **Treatment.** Refunds are summed per order (defensively, in case a second refund row ever appears) and charged to that order, so they count in the *order's* month. That ties the cost to the order that caused it, and it is how a per-order CM is defined. Refund amounts are always in rupees, including at the Pune stores.
- **What the refund data revealed.** Hyderabad's refund rate went from about 3% to 10% in August–November while the rest of the network stayed at 3%. That is the refund ring; see the README §8.5 and [`METHODOLOGY.md`](METHODOLOGY.md#5-refund-ring-detection).

---

## 7. Orders time-stamped before the customer's sign-up

- **Evidence.** 6,476 delivered orders (6,320 customers) carry an order time earlier than the customer's `signup_ts_utc`. The gap is short: median 4 hours, maximum 22 hours. That pattern fits a sign-up timestamp written when the account was verified, after the first order, rather than a real data error.
- **Impact.** None on our numbers. No metric filters orders by sign-up time; the cohorts (A4/A5) start from each customer's *first delivered order*, and sign-up month is used only for CAC (A10) and channel cohorts, where a shift of a few hours can only move accounts that signed up within hours of a month end.
- **Treatment.** Left as is and documented. Engineering should confirm which event `signup_ts` records.

## Other checks that found nothing to fix

| Check | Result |
|---|---|
| `order_id` unique after removing duplicate rows | Yes |
| Missing `delivered_minutes` on delivered orders | None. Minutes are missing on every cancelled order and only there |
| Negative or zero GMV on delivered orders | None after the paise fix |
| Discount greater than GMV | None |
| Store IDs in orders but not in `stores.csv` | None |
| App sessions with orders > sessions | None |

## Data that would change our confidence

- **A daily history of picker headcount.** `stores.csv` holds only today's `current_pickers`, so we cannot prove B03 lost pickers in September; we can only show it is the most stretched store now.
- **Randomised app-version assignment.** The v5.0 rollout was chosen by city, so the within-city comparison is the best available, not a controlled experiment.
- **Multi-touch attribution.** `acquisition_channel` is a single last-touch label.
