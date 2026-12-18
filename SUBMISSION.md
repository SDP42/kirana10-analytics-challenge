# Round 1 submission: team Outliers (6EC358)

Submit from the **Submission** tab of the Hack4Hack team workspace by **Wed 30 Dec 2026, 11:59 PM IST**. You can resubmit until the deadline; the last submission counts.

## 1. What to enter

| Field | What to enter |
|---|---|
| PDF | [`report/Outliers_Round1.pdf`](report/Outliers_Round1.pdf) (12 pages, ~1.1 MB) · same file on [Google Drive](https://drive.google.com/file/d/1Q_y3VdS1MC2YSHx5bpGGr6yTdKnUDImW/view?usp=sharing) |
| Code link | https://github.com/SDP42/kirana10-analytics-challenge |
| Dashboard link (bonus, up to +5 marks) | https://kirana10-outliers.streamlit.app |
| Video walkthrough (optional, not required by the brief) | https://drive.google.com/file/d/1r_u91dQIOfomOxM4Z29-Pt0LKShG3lOS/view?usp=sharing |

Both links also appear on page 1 of the PDF and in its appendix, as clickable links.

## 2. What is in the PDF

| Page | Content | Counts toward the 12-page limit? |
|---|---|---|
| 1 | **Answer sheet (Part A):** team name and code, links, A1–A10 | No |
| 2 | Executive summary: one-line answers to the CEO's six questions, ₹ at stake for each, monthly CM chart | Yes |
| 3 | **Q1** Can we trust the dashboard? Rebuild + reconciliation in ₹ | Yes |
| 4 | **Q2** Why CM per order fell: exact Sep→Nov margin bridge | Yes |
| 5 | **Q2 · Verdict** FEST50 splits baskets instead of growing demand | Yes |
| 6 | **Q3 · Verdict** App v5.0: keep it and finish the rollout (Simpson's paradox) | Yes |
| 7 | **Q4 · Verdict** Hyderabad refunds: an organised ring | Yes |
| 8 | **Verdict** Store operations: B03 and a slowing network | Yes |
| 9 | **Q5 · Verdict** Marketing: referral, not influencer | Yes |
| 10 | **Q6** 90-day plan: five ranked actions, ₹/month, how measured | Yes |
| 11 | **Method** Confidence and assumptions | Yes |
| 12 | **Appendix:** Apr→Nov bridge, reproducibility | No |

**Report body: 10 pages** (pages 2–11), within the 12-page limit.

## 3. Every requirement in the brief, and where it is met

| Requirement | Where | Status |
|---|---|---|
| One PDF named `TeamName_Round1.pdf` | `Outliers_Round1.pdf` | ✅ |
| Page 1 is the answer sheet | p.1 | ✅ |
| All ten Part A answers, in the requested units and precision | p.1; `outputs/tables/part_a_answers.csv` | ✅ |
| Report ≤ 12 pages, excluding the answer sheet and appendix | 10 pages | ✅ |
| Rebuilt dashboard, gap explained in ₹ | p.3 (per month: duplicates, test, cancelled) | ✅ |
| Margin bridge whose bars add up | p.4 (exact, zero residual, asserted in code) | ✅ |
| Each verdict has a number **and** a confidence sentence | pp.5–9, each with a coloured verdict box | ✅ |
| Answers to all six CEO questions | Q1–Q6 badges on pp.3–10; summary table p.2 | ✅ |
| 90-day plan: 3–5 actions, ranked, ₹/month, how measured | p.10 (5 actions) | ✅ |
| Reproducible code, public link | GitHub repo; `python run_all.py`; 7 tests | ✅ |
| Raw data not redistributed | `data/` is gitignored; only aggregates committed | ✅ |
| Dashboard (bonus) | Streamlit link, 8 tabs | ✅ |

## 4. Final checks already done (18 Dec 2026)

| Check | Result |
|---|---|
| Part A recomputed in SQL (SQLite), written separately from the pipeline | All ten answers identical |
| Fresh `git clone` of the public repo + raw data + `python run_all.py` | Every table rebuilt; Part A byte-identical; 7/7 tests pass |
| PDF page count and links | 12 pages; code and dashboard links are clickable |
| Live dashboard | Loads with no errors; 12 charts and 5 tables render |
| Repository is public | GitHub returns HTTP 200 without signing in |
| Commit history | Every commit authored by the team account, with no co-author lines |

## 5. On submission day

- [ ] **Wake the dashboard.** Open https://kirana10-outliers.streamlit.app and wait for it to load. Free Streamlit apps sleep after a few idle days, and judges should not land on a sleeping app.
- [ ] **Check the repository is public.** Open https://github.com/SDP42/kirana10-analytics-challenge in a private browser window.
- [ ] **Upload the PDF.** In the Submission tab, upload `report/Outliers_Round1.pdf`.
- [ ] **Paste both links** exactly as in section 1.
- [ ] **Submit,** and keep the confirmation screen or email.
- [ ] **Open the dashboard again around the shortlist announcement** (Sat 2 Jan 2027, 6:00 PM IST) so it is awake while judges look.

## 6. If you change anything before the deadline

```bash
python run_all.py
```

This rebuilds the tables, charts and PDF. Then run the tests:

```bash
python -m pytest tests -q
```

All 7 should pass. Then commit and push:

```bash
git add -A && git commit -m "<what changed>" && git push
```

Streamlit redeploys the dashboard automatically on push. Re-upload the new PDF to Hack4Hack.
