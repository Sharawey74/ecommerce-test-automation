"""Self-test for the JTL verdict: percentiles, error rate, sub-results, stress steps."""

from __future__ import annotations

from pathlib import Path

import pytest

from vv.utils.jtl import by_label, by_step, first_breach, percentile, read_samples

HEADER = "timeStamp,elapsed,label,responseCode,responseMessage,threadName,success\n"


def _write(tmp_path: Path, rows: list[tuple[int, int, str, str, str, bool]]) -> Path:
    path = tmp_path / "run.jtl"
    lines = [
        f"{ts},{ms},{label},{code},OK,{thread},{'true' if ok else 'false'}\n"
        for ts, ms, label, code, thread, ok in rows
    ]
    path.write_text(HEADER + "".join(lines), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("values", "pct", "expected"),
    [([], 95, 0.0), ([5], 95, 5.0), (list(range(1, 101)), 95, 95.0), ([3, 1, 2], 50, 2.0)],
)
def test_percentile_nearest_rank(values: list[int], pct: float, expected: float) -> None:
    assert percentile(values, pct) == expected


def test_by_label_counts_errors_and_skips_subresults(tmp_path: Path) -> None:
    rows = [(i, 100, "GET /api/quotes", "200", "Visitors 1-1", True) for i in range(99)]
    rows.append((99, 2500, "GET /api/quotes", "503", "Visitors 1-1", False))
    rows.append((100, 9999, "GET /-0", "200", "Visitors 1-1", True))  # embedded resource
    samples = read_samples(_write(tmp_path, rows))

    quotes, total = by_label(samples)

    assert (quotes.name, quotes.count, quotes.errors) == ("GET /api/quotes", 100, 1)
    assert quotes.error_pct == 1.0
    assert quotes.p95_ms == 100
    assert not quotes.passed  # 1 % errors is not under 1 %
    assert total.count == 100


def test_by_step_orders_steps_and_finds_first_breach(tmp_path: Path) -> None:
    rows = [
        (2000, 300, "GET /", "200", "Step 2: 25 users 2-1", True),
        (1000, 200, "GET /", "200", "Step 1: 10 users 1-1", True),
        (3000, 2500, "GET /", "200", "Step 3: 50 users 3-1", True),
        (4000, 400, "GET /", "500", "Step 4: 100 users 4-1", False),
    ]
    steps = by_step(read_samples(_write(tmp_path, rows)))

    assert [s.name for s in steps] == [
        "Step 1: 10 users",
        "Step 2: 25 users",
        "Step 3: 50 users",
        "Step 4: 100 users",
    ]
    breach = first_breach(steps)
    assert breach is not None
    assert breach.name == "Step 3: 50 users"
