"""Median page-load timing per test case over suite runs, with a verdict per metric.

Reads the CSV written by ``timing_log``. Per day only the last run counts, and per run the last
row of a TC; the median is taken across those runs. Verdicts use the thresholds in ``vv.config``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from vv import config
from vv.config import Threshold

GOOD, NEEDS_WORK, POOR = "good", "needs improvement", "poor"
_RANK = {GOOD: 0, NEEDS_WORK: 1, POOR: 2}


def verdict(value_ms: float, threshold: Threshold) -> str:
    if value_ms <= threshold.good_ms:
        return GOOD
    if value_ms > threshold.poor_ms:
        return POOR
    return NEEDS_WORK


@dataclass(frozen=True, slots=True)
class TcTiming:
    tc: str
    runs: int
    ttfb_ms: float
    dom_ready_ms: float
    load_ms: float

    @property
    def verdicts(self) -> tuple[str, str, str]:
        return (
            verdict(self.ttfb_ms, config.TTFB),
            verdict(self.dom_ready_ms, config.DOM_READY),
            verdict(self.load_ms, config.LOAD),
        )

    @property
    def overall(self) -> str:
        """The worst of the three verdicts."""
        return max(self.verdicts, key=_RANK.__getitem__)


def _tc_key(tc: str) -> tuple[int, ...]:
    """'TC2.10' sorts after 'TC2.9'."""
    return tuple(int(p) for p in tc.removeprefix("TC").split(".") if p.isdigit())


def _day(run_id: str) -> str:
    """'20261123T163729' -> '20261123'."""
    return run_id.split("T")[0]


def summarize(path: Path) -> list[TcTiming]:
    """One median row per TC, ordered TC1.1, TC1.2, ...

    Only the last run of each day counts, so a day with several runs is not weighted more.
    """
    last: dict[tuple[str, str], dict[str, str]] = {}
    latest_of_day: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        day = _day(row["run_id"])
        latest_of_day[day] = max(latest_of_day.get(day, ""), row["run_id"])
    for row in rows:
        if latest_of_day[_day(row["run_id"])] == row["run_id"]:
            last[(row["tc"], row["run_id"])] = row
    by_tc: dict[str, list[dict[str, str]]] = {}
    for (tc, _), row in last.items():
        by_tc.setdefault(tc, []).append(row)
    return [
        TcTiming(
            tc=tc,
            runs=len(rows),
            ttfb_ms=median(float(r["ttfb_ms"]) for r in rows),
            dom_ready_ms=median(float(r["dom_ready_ms"]) for r in rows),
            load_ms=median(float(r["load_ms"]) for r in rows),
        )
        for tc, rows in sorted(by_tc.items(), key=lambda item: _tc_key(item[0]))
    ]


def to_markdown(rows: list[TcTiming]) -> str:
    lines = [
        "| TC | Runs | TTFB ms | DOM ready ms | Load ms | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        t, d, lo = r.verdicts
        lines.append(
            f"| {r.tc} | {r.runs} | {r.ttfb_ms:.0f} ({t}) | {r.dom_ready_ms:.0f} ({d}) "
            f"| {r.load_ms:.0f} ({lo}) | {r.overall} |"
        )
    return "\n".join(lines) + "\n"
