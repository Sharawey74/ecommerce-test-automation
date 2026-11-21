"""Append page-load timings to a CSV, one row per timed page of a test case.

Timings are recorded here and judged later against the thresholds in ``vv.config``;
a functional test never asserts on them.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from vv import config
from vv.utils.page_timer import Timing

RecordTiming = Callable[[str], None]
"""Type of the ``page_timing`` fixture: call it with the TC id after the timed navigation."""

FIELDS = ("run_id", "timestamp", "tc", "url", "ttfb_ms", "dom_ready_ms", "load_ms")


def new_run_id() -> str:
    """A run id that sorts by start time, e.g. ``20261121T143005``."""
    return datetime.now().strftime("%Y%m%dT%H%M%S")


def append_timing(
    run_id: str, tc: str, url: str, timing: Timing, path: Path = config.TIMING_CSV
) -> None:
    """Append one row, writing the header first when the file is new or empty."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(FIELDS)
        writer.writerow(
            (
                run_id,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                tc,
                url,
                f"{timing.ttfb_ms:.0f}",
                f"{timing.dom_ready_ms:.0f}",
                f"{timing.load_ms:.0f}",
            )
        )
