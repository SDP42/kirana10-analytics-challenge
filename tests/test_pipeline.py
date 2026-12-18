"""Sanity checks on the generated outputs. Run after run_all.py:

python -m pytest tests -q
"""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="module")
def metrics():
    return json.loads((TAB / "metrics.json").read_text())


@pytest.fixture(scope="module")
def answers():
    a = pd.read_csv(TAB / "part_a_answers.csv")
    return {(r.question, r.item): r.answer for r in a.itertuples()}


def test_dashboard_rebuild_matches_ceo_figures(metrics):
    d = metrics["dashboard"]
    assert round(d["dash_gmv_apr"] / 1e7, 2) == 2.04
    assert round(d["dash_gmv_nov"] / 1e7, 2) == 3.70


def test_reconciliation_ties_row_by_row():
    rec = pd.read_csv(TAB / "dashboard_reconciliation.csv", index_col=0)
    rebuilt = rec.dashboard_gmv + rec.less_duplicates + rec.less_test_orders + rec.less_cancelled
    assert (rebuilt - rec.clean_delivered_gmv).abs().max() < 1e-4


@pytest.mark.parametrize("key", ["bridge", "bridge_apr"])
def test_margin_bridge_adds_up(metrics, key):
    b = metrics[key]
    assert abs(b["start"] + sum(v for _, v in b["rows"]) - b["end"]) < 1e-9


def test_dashboard_bridge_matches_pipeline(metrics):
    """The dashboard rebuilds the bridge from aggregates; it must equal the row-level bridge."""
    src = (ROOT / "dashboard" / "app.py").read_text()
    fn = src[src.index("def bridge(") : src.index("# ---", src.index("def bridge("))]
    ns = {"pd": pd, "GW": 0.018, "COGS": 0.76, "RIDER_MIN": 1.5}
    exec(fn, ns)
    sm = pd.read_csv(TAB / "dash_store_month.csv")
    s0, s1, rows = ns["bridge"](sm, "2026-09", "2026-11")
    assert abs(s0 - metrics["bridge"]["start"]) < 1e-9
    assert abs(s1 - metrics["bridge"]["end"]) < 1e-9
    for (_, v_dash), (_, v_pipe) in zip(rows, metrics["bridge"]["rows"], strict=True):
        assert abs(v_dash - v_pipe) < 1e-9


def test_part_a_answers_are_stable(answers):
    """Pins the submitted answers so any later code change that moves them is caught."""
    assert answers[("A1", "Clean delivered orders")] == "473,660"
    assert answers[("A2", "Oct 2026 net revenue (Rs)")] == "24,441,777"
    assert answers[("A3", "CM/order Sep 2026 (Rs)")] == "18.13"
    assert answers[("A3", "CM/order Nov 2026 (Rs)")] == "-69.92"
    assert answers[("A6", "First week late share > 25% (Monday)")] == "2026-09-07"
    assert answers[("A7", "Customer accounts in group")] == "126"
    assert answers[("A8", "Verdict")] == "better"
    assert answers[("A10", "Cheapest channel")] == "referral"


def test_plan_has_three_to_five_ranked_actions():
    plan = pd.read_csv(TAB / "plan_90d.csv")
    assert 3 <= len(plan) <= 5
    assert (plan.monthly_rs_impact > 0).all()
    assert plan.monthly_rs_impact.is_monotonic_decreasing
