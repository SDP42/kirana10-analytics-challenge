"""Shared paths and business constants for the Kirana10 analysis."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "Kirana10_Round1_Dataset"
CLEAN_DIR = ROOT / "data" / "clean"
TABLES_DIR = ROOT / "outputs" / "tables"
CHARTS_DIR = ROOT / "outputs" / "charts"

# Business reports in IST (UTC+5:30); weeks start Monday.
IST_OFFSET = "5h30min"

# Test data (data team notes)
QA_PREFIX = "QA"
LAB_STORE = "S000"

# Stores whose new POS system records money in paise from this IST date on.
# Found in profiling: P01-P03 median gmv jumps ~88x at 2026-09-15 00:00 IST
# with no overlap of small/large values on either side of the boundary.
PAISE_STORES = ["P01", "P02", "P03"]
PAISE_FROM_IST = "2026-09-15"
MONEY_COLS = ["gmv", "discount", "delivery_fee"]

# Finance cost model (problem statement section 04)
COGS_RATE = 0.76
RIDER_BASE = 32.0
RIDER_PER_MIN = 1.50
PACKAGING = 6.0
GATEWAY_RATE = 0.018
GATEWAY_METHODS = ["UPI", "card"]
LATE_BUFFER_MIN = 5  # late = delivered_minutes > promised_minutes + 5

# The CEO's BI dashboard figures
DASH_GMV_APR = 2.04e7
DASH_GMV_NOV = 3.70e7
