"""Per-step numbers from a k6 web-dashboard HTML export (10-second snapshots).

    python scripts/k6_steps.py reports/k6-quickpizza-stress.html 50,100,200,300,400,500
    python scripts/k6_steps.py reports/k6-quickpizza-load.html 500 -v     # also every 10 s window

A window belongs to a step when its active users are within 3 % of the step's target
(ramp windows are left out).
"""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# trend values in a snapshot: avg, max, med, min, p(90), p(95), p(99)
_MAX, _P95 = 1, 5


@dataclass(frozen=True)
class Window:
    t_s: float
    vus: float
    reqs: float
    p95_ms: float
    max_ms: float
    fail_rate: float
    connect_max_ms: float


def read_windows(html: Path) -> list[Window]:
    text = html.read_text(encoding="utf-8")
    match = re.search(r'<script id="data"[^>]*>([^<]+)</script>', text)
    if match is None:
        raise ValueError(f"{html} is not a k6 web-dashboard export")
    events = [
        json.loads(line)
        for line in gzip.decompress(base64.b64decode(match.group(1))).decode().splitlines()
        if line.strip()
    ]
    names = sorted(n for e in events if e["event"] == "metric" for n in e["data"])
    ix = {n: i for i, n in enumerate(names)}
    windows: list[Window] = []
    start: float | None = None
    for e in events:
        data: list[list[Any]] = e["data"]
        if e["event"] != "snapshot" or len(data) != len(names):
            continue

        def get(name: str, pos: int, d: list[list[Any]] = data) -> float:
            values = d[ix[name]]
            return float(values[pos]) if len(values) > pos else 0.0

        t = get("time", 0) / 1000
        start = t if start is None else start
        windows.append(
            Window(
                t - start,
                get("vus", 0),
                get("http_reqs", 0),
                get("http_req_duration", _P95),
                get("http_req_duration", _MAX),
                get("http_req_failed", 0),
                get("http_req_connecting", _MAX),
            )
        )
    return windows


def step_table(windows: list[Window], steps: list[int]) -> str:
    rows = [
        "| Users | Windows | Requests | req/s | Errors | p95 (median of windows) "
        "| p95 (worst window) | Max |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for users in steps:
        w = [x for x in windows if abs(x.vus - users) <= max(2, users * 0.03)]
        if not w:
            continue
        n = sum(x.reqs for x in w)
        errors = sum(x.fail_rate * x.reqs for x in w) / n * 100 if n else 0.0
        p95 = sorted(x.p95_ms for x in w if x.reqs)
        rows.append(
            f"| {users} | {len(w)} | {n:,.0f} | {n / (10 * len(w)):.1f} | {errors:.2f} % "
            f"| {p95[len(p95) // 2]:,.0f} ms | {p95[-1]:,.0f} ms "
            f"| {max(x.max_ms for x in w):,.0f} ms |"
        )
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("html", type=Path)
    parser.add_argument("steps", help="comma-separated user counts, e.g. 50,100,200")
    parser.add_argument("-v", "--verbose", action="store_true", help="print every 10 s window")
    args = parser.parse_args()
    windows = read_windows(args.html)
    if args.verbose:
        for x in windows:
            print(
                f"{x.t_s:5.0f}s users={x.vus:4.0f} reqs={x.reqs:5.0f} p95={x.p95_ms:6.0f} ms "
                f"max={x.max_ms:6.0f} ms errors={x.fail_rate:.3f} "
                f"connect_max={x.connect_max_ms:6.0f} ms"
            )
    print(step_table(windows, [int(s) for s in args.steps.split(",")]))


if __name__ == "__main__":
    main()
