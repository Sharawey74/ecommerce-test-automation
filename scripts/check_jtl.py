"""Verdict for one JMeter run: p95 < 2,000 ms and errors < 1 % per sampler. Exit 1 on a breach.

Usage: python scripts/check_jtl.py reports/<plan>.jtl [--by-step]
--by-step also prints one row per thread group and names the first step that breaches
(for the stress test).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vv.utils.jtl import by_label, by_step, first_breach, read_samples, to_table


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jtl", type=Path)
    parser.add_argument("--by-step", action="store_true", help="group by thread group too")
    args = parser.parse_args()
    if not args.jtl.exists():
        print(f"no result file at {args.jtl}", file=sys.stderr)
        return 2

    samples = read_samples(args.jtl)
    if not samples:
        print(f"{args.jtl} holds no samples", file=sys.stderr)
        return 2
    labels = by_label(samples)
    print(f"Per sampler ({args.jtl.name})")
    print(to_table(labels))

    if args.by_step:
        steps = by_step(samples)
        print("\nPer step")
        print(to_table(steps))
        breach = first_breach(steps)
        print(
            f"\nFirst step over the limits: {breach.name}"
            if breach
            else "\nNo step crossed the limits."
        )

    failed = [r.name for r in labels if not r.passed]
    print(f"\nVERDICT: {'FAIL (' + ', '.join(failed) + ')' if failed else 'PASS'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
