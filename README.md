# Kirana10: why a fast-growing grocery app loses money on every order

Hack4Hack Analytics Challenge 2026, Round 1. Reproducible code for the Part A answer sheet, the Part B board report and an interactive dashboard.

**Live dashboard:** https://kirana10-outliers.streamlit.app · **Report:** [report/Outliers_Round1.pdf](report/Outliers_Round1.pdf) · Team **Outliers** (6EC358)

## The answer in one paragraph

GMV growth (+82% April to November) is real, and the BI dashboard overstates November by only 4.7% (it counts duplicates, test orders and cancelled orders). But contribution margin went from **+₹13.6 lakh in April to −₹62.3 lakh in November**. 93% of the September-to-November collapse (₹18.13 → −₹69.92 per order) is the **FEST50** coupon: ₹150 flat off a ₹299 minimum basket. It added no demand. Existing customers spent the same per month, but cut their baskets to just above ₹299 and ordered more often. Other findings: **app v5.0 is better** in every city (it only looks worse pooled, a Simpson's paradox); a **126-account refund ring** working with 4 Hyderabad riders took ₹20.6 lakh; store **B03** has been late on ~69% of orders since 7 Sep; influencer marketing costs 32× referral per sign-up. A five-action 90-day plan is worth about ₹79 lakh a month.

## Reproduce

```bash
pip install -r requirements.txt
# put the six competition CSVs in data/raw/Kirana10_Round1_Dataset/ (not redistributed here)
python src/clean.py        # cleaning + cost model  -> data/clean/*.pkl, outputs/tables/cleaning_log.csv
python src/part_a.py       # Part A answers         -> outputs/tables/part_a_answers.csv
python src/part_b.py       # Part B analysis        -> outputs/tables/*.csv, metrics.json
python src/charts.py       # report charts          -> outputs/charts/*.png
python src/build_report.py # report                 -> report/report.html, report/<Team>_Round1.pdf
streamlit run dashboard/app.py
```

Set `TEAM_NAME`, `TEAM_CODE`, `CODE_LINK` and `DASH_LINK` as environment variables before `build_report.py` to fill the answer-sheet header.

## Cleaning decisions

| Issue | How it was found | Treatment |
|---|---|---|
| Ingestion retries | 2,886 rows identical in every column | `drop_duplicates()` on full rows |
| Test data | `QA*` customer IDs, store `S000` (758 QA orders were at real stores) | removed from orders, customers and sign-up counts |
| Pune POS in paise | P01–P03 median GMV jumps ~88× at 15 Sep 2026 00:00 IST, with no overlap either side | money columns ÷100 from that moment |
| Time zone | all `_utc` columns | converted to IST before any month, week (Monday) or day logic |
| Refund units | refunds system always in rupees | used as is, summed per order, counted in the order's month |

## Repository layout

```
src/config.py        constants: paths, cost model, paise switch, test-data rules
src/clean.py         load, clean, IST, contribution margin per order
src/part_a.py        the ten answer-sheet numbers
src/part_b.py        reconciliation, exact margin bridge, verdict metrics, 90-day plan sizing, dashboard aggregates
src/charts.py        static charts (zero-based axes, no dual axes)
src/build_report.py  HTML + PDF report; every number read from outputs/tables
dashboard/app.py     Streamlit dashboard (reads aggregated tables only)
outputs/             generated tables and charts
report/              generated report
```

The raw dataset is not committed, as required by the competition rules. The dashboard and report use only aggregated outputs.
