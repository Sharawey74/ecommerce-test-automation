"""Read a JMeter CSV result file (.jtl) and judge it: p95 and error rate per sampler.

Pass criteria (docs/test-cases.md section 4): p95 < 2,000 ms and errors < 1 % for every sampler.
Embedded-resource sub-results ('GET /-0', 'GET /-1', ...) are left out of the verdict; their
time is already inside the parent sample. ``by_step`` groups a stress run by thread group.
"""

from __future__ import annotations

import csv
import math
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

P95_LIMIT_MS = 2000.0
ERROR_LIMIT_PCT = 1.0

_SUBRESULT = re.compile(r"-\d+$")
_THREAD_NUM = re.compile(r"\s+\d+-\d+$")


@dataclass(frozen=True, slots=True)
class Sample:
    timestamp_ms: int
    elapsed_ms: int
    label: str
    code: str
    success: bool
    thread: str

    @property
    def step(self) -> str:
        """Thread group name, e.g. 'Step 3: 50 users' from 'Step 3: 50 users 3-12'."""
        return _THREAD_NUM.sub("", self.thread)


@dataclass(frozen=True, slots=True)
class Stats:
    name: str
    count: int
    errors: int
    p95_ms: float
    avg_ms: float

    @property
    def error_pct(self) -> float:
        return 100.0 * self.errors / self.count if self.count else 0.0

    @property
    def passed(self) -> bool:
        return self.p95_ms < P95_LIMIT_MS and self.error_pct < ERROR_LIMIT_PCT


def read_samples(path: Path, include_subresults: bool = False) -> list[Sample]:
    with path.open(newline="", encoding="utf-8") as f:
        samples = [
            Sample(
                timestamp_ms=int(row["timeStamp"]),
                elapsed_ms=int(row["elapsed"]),
                label=row["label"],
                code=row["responseCode"],
                success=row["success"].strip().lower() == "true",
                thread=row["threadName"],
            )
            for row in csv.DictReader(f)
        ]
    if include_subresults:
        return samples
    return [s for s in samples if not _SUBRESULT.search(s.label)]


def percentile(values: list[int], pct: float) -> float:
    """Nearest-rank percentile; 0 for no values."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return float(ordered[rank - 1])


def _stats(name: str, samples: list[Sample]) -> Stats:
    elapsed = [s.elapsed_ms for s in samples]
    return Stats(
        name=name,
        count=len(samples),
        errors=sum(not s.success for s in samples),
        p95_ms=percentile(elapsed, 95),
        avg_ms=sum(elapsed) / len(elapsed) if elapsed else 0.0,
    )


def _group(samples: Iterable[Sample], key: Callable[[Sample], str]) -> list[Stats]:
    groups: dict[str, list[Sample]] = {}
    for s in samples:
        groups.setdefault(key(s), []).append(s)
    return [_stats(name, group) for name, group in groups.items()]


def by_label(samples: list[Sample]) -> list[Stats]:
    """One row per sampler, in first-seen order, plus a 'TOTAL' row."""
    return [*_group(samples, lambda s: s.label), _stats("TOTAL", samples)]


def by_step(samples: list[Sample]) -> list[Stats]:
    """One row per thread group (stress steps), ordered by when the step started."""
    first: dict[str, int] = {}
    for s in samples:
        first[s.step] = min(first.get(s.step, s.timestamp_ms), s.timestamp_ms)
    return sorted(_group(samples, lambda s: s.step), key=lambda st: first[st.name])


def first_breach(steps: list[Stats]) -> Stats | None:
    """The first stress step where p95 or the error rate crosses its limit."""
    return next((st for st in steps if not st.passed), None)


def to_table(rows: list[Stats]) -> str:
    lines = [
        f"{'Name':<40} {'Count':>7} {'Err %':>7} {'Avg ms':>8} {'p95 ms':>8}  Verdict",
    ]
    for r in rows:
        lines.append(
            f"{r.name:<40} {r.count:>7} {r.error_pct:>7.2f} {r.avg_ms:>8.0f} {r.p95_ms:>8.0f}  "
            f"{'pass' if r.passed else 'FAIL'}"
        )
    return "\n".join(lines)
