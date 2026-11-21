"""Print the median page-load timing per TC with verdicts, and save it as Markdown.

Usage: python scripts/timing_report.py [reports/timing.csv] [--out reports/timing_report.md]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vv import config
from vv.utils.timing_report import summarize, to_markdown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path, default=config.TIMING_CSV)
    parser.add_argument("--out", type=Path, default=config.REPORTS_DIR / "timing_report.md")
    args = parser.parse_args()
    if not args.csv.exists():
        print(f"no timing file at {args.csv}", file=sys.stderr)
        return 1
    table = to_markdown(summarize(args.csv))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(table, encoding="utf-8")
    print(table, end="")
    print(f"\nsaved {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
