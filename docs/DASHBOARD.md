# Dashboard guide

**Live:** https://kirana10-outliers.streamlit.app · **Source:** [`dashboard/app.py`](../dashboard/app.py) · **Run locally:** `streamlit run dashboard/app.py`

The dashboard is the interactive version of the board report. It answers the same questions and uses the same numbers, but lets the reader change the cities and months and see the analysis update. It is built only from aggregated tables in [`outputs/tables/`](../outputs/tables/), so no raw customer or order data is published.

*The free Streamlit tier sleeps after a few idle days. The first visit wakes it in about 30 seconds.*

---

## Layout

- **Sidebar.** A **Cities** filter (all 7 selected by default). Most tabs respond to it.
- **Headline row.** Five November figures for the selected cities:
  - clean orders, with growth vs April;
  - GMV, with growth vs April;
  - net revenue, with growth vs April;
  - CM per order, with the change vs September;
  - total CM.
- **Eight tabs,** one per report section.

## Tabs

| Tab | Report page | What it shows | What you can change |
|---|---|---|---|
| **Trust the dashboard** | p.3 (Q1) | BI dashboard GMV next to clean GMV by month; a reconciliation table (dashboard − duplicates − test − cancelled = clean); total CM by month | City filter (CM chart) |
| **Margin bridge** | p.4 (Q2) | A waterfall of CM per order between any two months, split into the same eight causes as the report, plus a table of ₹ per order and ₹ per month | **From** and **To** month; city filter. Any month pair recomputes exactly |
| **FEST50** | p.5 | FEST50 discount Oct–Nov, CM per FEST50 order, share of orders from existing customers, and share of baskets at ₹299–349. Then three charts for the mature customer base (spend, orders and basket per buyer) and FEST50 discount by month | City filter |
| **App v5.0** | p.6 (Q3) | Pooled vs within-city conversion; v4.9 vs v5.0 conversion bars per city, with the difference and v5.0 share | **Months** (Sep–Nov) |
| **Refunds** | p.7 (Q4) | Amount refunded to the ring, accounts / phones, ring riders' refund rate vs others, ring share of refunds since August, and monthly refunds stacked as ring vs other | — |
| **Stores** | p.8 | Weekly late share for any store (B03 by default, with the 25% line); a store table with orders, late share, minutes, pickers, orders per picker, CM and refund per order | **Store**; **Month** for the table; city filter |
| **Marketing** | p.9 (Q5) | CAC by channel by month (log scale, since influencer is 10–30× the others), and channel quality for September sign-ups over their first 60 days | — |
| **90-day plan** | p.10 (Q6) | The five actions ranked by monthly ₹ impact, with how each is measured | — |

## Screenshots

Captured from the app on 18 Dec 2026, with all cities selected unless noted.

**Overview: headline KPIs and city filter**
![Overview](images/00_overview.png)

**Tab 1 · Trust the dashboard:** BI GMV vs clean GMV, reconciliation table, CM by month
![Trust the dashboard](images/01_trust_the_dashboard.png)

**Tab 2 · Margin bridge, September → November:** FEST50 is −₹82.17 of the −₹88.05 fall
![Margin bridge Sep to Nov](images/02_margin_bridge_sep_nov.png)

**Tab 2 · Margin bridge, April → November:** the refund ring becomes the #2 cause (−₹7.32)
![Margin bridge Apr to Nov](images/02b_margin_bridge_apr_nov.png)

**City filter, Hyderabad only:** every number recomputes; the ring costs −₹44.61 per order
![Hyderabad only](images/02c_hyderabad_filter.png)

**Tab 3 · FEST50:** same spend per buyer, more and smaller orders
![FEST50](images/03_fest50.png)

**Tab 4 · App v5.0:** pooled vs within-city conversion
![App v5.0](images/04_app_v5.png)

**Tab 5 · Refunds:** the ring's share of refunds by month
![Refund ring](images/05_refund_ring.png)

**Tab 6 · Stores:** B03's weekly late share and the store table
![Stores](images/06_stores.png)

**Tab 7 · Marketing:** CAC by channel and 60-day customer quality
![Marketing](images/07_marketing.png)

**Tab 8 · 90-day plan:** five actions ranked by monthly ₹ impact
![90-day plan](images/08_90_day_plan.png)

## Things to try

- **Margin bridge → From: Apr, To: Nov.** The Hyderabad ring becomes the second-biggest bar (−₹7.32 per order). Compare **Sep → Nov**, where FEST50 dominates and the ring looks small because it peaked in September–October.
- **Margin bridge, with only Hyderabad selected.** The ring's share of the fall grows sharply.
- **Stores → B03.** The weekly late share jumps from ~3% to 55% in the week of 7 September and stays above 50%. Then pick any other store for comparison.
- **App v5.0 → select one month at a time.** v5.0 wins in every city where it ran, in every month. In September it ran only in Pune, Jaipur and Lucknow; the metros got it from October.

## How the numbers stay consistent

- **Same source files.** The dashboard reads the files [`src/part_b.py`](../src/part_b.py) writes: `dash_store_month.csv`, `dash_store_week.csv`, `dash_sessions_month.csv`, `metrics.json` and the analysis tables.
- **Exact bridge.** The bridge is rebuilt from monthly sums of each product term (for example Σ discount·fest·noncod), so it is exact for any city subset. A test checks it against the order-level bridge.
- **Same constants.** Months are IST and the cost constants match finance's model, as in the report.

## Deployment

The app is deployed on Streamlit Community Cloud from the `main` branch of this repository and installs [`requirements.txt`](../requirements.txt). It redeploys on every push.
