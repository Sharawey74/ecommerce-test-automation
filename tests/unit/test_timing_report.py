"""Self-test for the timing report: medians over runs, last row per run, verdicts, order."""

from __future__ import annotations

from pathlib import Path

import pytest

from vv.config import Threshold
from vv.utils.page_timer import Timing
from vv.utils.timing_log import append_timing
from vv.utils.timing_report import GOOD, NEEDS_WORK, POOR, summarize, to_markdown, verdict


@pytest.mark.parametrize(
    ("value", "expected"),
    [(500, GOOD), (800, GOOD), (801, NEEDS_WORK), (1800, NEEDS_WORK), (1801, POOR)],
)
def test_verdict_boundaries(value: float, expected: str) -> None:
    assert verdict(value, Threshold(good_ms=800, poor_ms=1800)) == expected


def test_median_over_runs_and_last_row_per_run(tmp_path: Path) -> None:
    path = tmp_path / "timing.csv"
    append_timing("r1", "TC1.2", "u", Timing(100, 1000, 2000), path)
    append_timing("r2", "TC1.2", "u", Timing(9999, 9999, 9999), path)  # replaced below
    append_timing("r2", "TC1.2", "u", Timing(300, 3000, 4000), path)
    append_timing("r3", "TC1.2", "u", Timing(200, 2000, 3000), path)

    [row] = summarize(path)

    assert (row.tc, row.runs) == ("TC1.2", 3)
    assert (row.ttfb_ms, row.dom_ready_ms, row.load_ms) == (200, 2000, 3000)
    assert row.verdicts == (GOOD, GOOD, GOOD)


def test_only_last_run_of_each_day_counts(tmp_path: Path) -> None:
    path = tmp_path / "timing.csv"
    append_timing("20261121T200026", "TC1.1", "u", Timing(100, 100, 100), path)
    append_timing("20261123T161909", "TC1.1", "u", Timing(9000, 9000, 9000), path)  # same day
    append_timing("20261123T163729", "TC1.1", "u", Timing(300, 300, 300), path)

    [row] = summarize(path)

    assert row.runs == 2
    assert row.ttfb_ms == 200


def test_overall_is_worst_metric_and_tcs_sorted(tmp_path: Path) -> None:
    path = tmp_path / "timing.csv"
    append_timing("r1", "TC2.10", "u", Timing(100, 100, 100), path)
    append_timing("r1", "TC2.9", "u", Timing(100, 100, 7000), path)
    append_timing("r1", "TC1.1", "u", Timing(1000, 100, 100), path)

    rows = summarize(path)

    assert [r.tc for r in rows] == ["TC1.1", "TC2.9", "TC2.10"]
    assert [r.overall for r in rows] == [NEEDS_WORK, POOR, GOOD]
    assert "| TC2.9 | 1 |" in to_markdown(rows)
