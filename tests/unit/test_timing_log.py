"""Self-test for the timing CSV: header once, one row per call, values in milliseconds."""

from __future__ import annotations

import csv
from pathlib import Path

from vv.utils.page_timer import Timing
from vv.utils.timing_log import FIELDS, append_timing, new_run_id


def _read(path: Path) -> list[list[str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_first_row_writes_header(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "timing.csv"
    append_timing("r1", "TC1.2", "https://x/", Timing(120.4, 900.6, 1500.0), path)

    rows = _read(path)

    assert rows[0] == list(FIELDS)
    assert len(rows) == 2
    row = dict(zip(FIELDS, rows[1], strict=True))
    assert (row["run_id"], row["tc"], row["url"]) == ("r1", "TC1.2", "https://x/")
    assert (row["ttfb_ms"], row["dom_ready_ms"], row["load_ms"]) == ("120", "901", "1500")


def test_later_rows_append_without_header(tmp_path: Path) -> None:
    path = tmp_path / "timing.csv"
    for tc in ("TC1.2", "TC2.1", "TC3.1"):
        append_timing("r1", tc, "https://x/", Timing(1, 2, 3), path)

    rows = _read(path)

    assert rows.count(list(FIELDS)) == 1
    assert [r[2] for r in rows[1:]] == ["TC1.2", "TC2.1", "TC3.1"]


def test_empty_file_gets_header(tmp_path: Path) -> None:
    path = tmp_path / "timing.csv"
    path.touch()
    append_timing("r1", "TC1.2", "https://x/", Timing(1, 2, 3), path)

    assert _read(path)[0] == list(FIELDS)


def test_run_id_is_sortable_timestamp() -> None:
    run_id = new_run_id()
    assert len(run_id) == 15
    assert run_id[8] == "T"
    assert run_id.replace("T", "").isdigit()
