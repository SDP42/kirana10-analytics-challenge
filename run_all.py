"""Rebuild everything from the raw CSVs in one command.

python run_all.py              # clean -> Part A -> Part B -> charts -> report PDF
python run_all.py --no-report  # skip the PDF (no Chrome needed)
"""

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = ["clean.py", "part_a.py", "part_b.py", "charts.py", "build_report.py"]


def main() -> None:
    steps = STEPS[:-1] if "--no-report" in sys.argv else STEPS
    for step in steps:
        start = time.time()
        print(f"-> {step}", flush=True)
        subprocess.run([sys.executable, str(ROOT / "src" / step)], check=True, cwd=ROOT)
        print(f"   done in {time.time() - start:.1f}s", flush=True)
    print("\nPart A answers: outputs/tables/part_a_answers.csv")


if __name__ == "__main__":
    main()
