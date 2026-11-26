"""Pytest plugin: one readable line per test while the suite runs, instead of pytest's dots.

Enabled with ``--live`` (see tests/conftest.py); scripts/run.ps1 passes it. Output per test::

      TS1 Login and account
      PASS TC1.1  register new user                                      19.14 s
      SKIP TC2.2  search top                                              4.30 s
             -> site unavailable: HTTP 503 at https://automationexercise.com/products

Functional tests (``test_tcN_M_...``) get their TC id and the scenario title from the module
docstring; unit tests are listed by test name under their file name. On a real terminal the
line shows ``RUN`` while the test is running and is then overwritten with the result.
"""

from __future__ import annotations

import re
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest

TC_NAME = re.compile(r"^test_tc(\d+)_(\d+)_(.+)$")
MARKUP = {
    "PASS": {"green": True},
    "FAIL": {"red": True, "bold": True},
    "SKIP": {"yellow": True},
    "XFAIL": {"yellow": True},
    "XPASS": {"red": True},
    "RUN": {"cyan": True},
}


def _label(item: pytest.Item) -> str:
    """'TC1.1  register new user' for a TC, else the test name; cut to fit the column."""
    m = TC_NAME.match(item.name)
    if m:
        label = f"TC{m[1]}.{m[2]}".ljust(7) + m[3].replace("_", " ")
        width = 52 + 7
    else:
        label, width = item.name, 59
    if len(label) > width - 1:
        label = label[: width - 4] + "..."
    return label


def _group(item: pytest.Item) -> str:
    """Scenario title ('TS1 Login and account') for a TC, else the test file name."""
    path = Path(str(item.path))
    if TC_NAME.match(item.name):
        doc = (getattr(item.module, "__doc__", None) or "").strip()  # type: ignore[attr-defined]
        if doc:
            return doc.splitlines()[0].split(" (")[0].rstrip(".")
    return path.name


def _reason(report: pytest.TestReport) -> str:
    """First line of the failure or skip message."""
    longrepr = report.longrepr
    if report.skipped and isinstance(longrepr, tuple):
        text = str(longrepr[2]).removeprefix("Skipped: ")
    else:
        crash = getattr(longrepr, "reprcrash", None)
        text = crash.message if crash is not None else str(longrepr or "")
    if report.when != "call" and report.failed:
        text = f"error in {report.when}: {text}"
    lines = text.strip().splitlines()
    first = (lines[0] if lines else "").replace("selenium.common.exceptions.", "")
    return first if len(first) <= 70 else first[:67] + "..."


class LiveReport:
    def __init__(self, config: pytest.Config) -> None:
        self.config = config
        self.group: str | None = None
        self.status: dict[str, str] = {}
        self.reason: dict[str, str] = {}
        self.seconds: dict[str, float] = {}
        self.items: dict[str, pytest.Item] = {}

    @property
    def tr(self) -> Any:
        return self.config.pluginmanager.getplugin("terminalreporter")

    # Blank out pytest's own '.', 'F', 's' letters; the category still feeds the final summary.
    @pytest.hookimpl(wrapper=True)
    def pytest_report_teststatus(
        self, report: pytest.TestReport, config: pytest.Config
    ) -> Generator[None, Any, Any]:
        result = yield
        if result and isinstance(result, tuple) and len(result) == 3:
            return (result[0], "", result[2])
        return result

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        self.items = {i.nodeid: i for i in session.items}
        n = len(session.items)
        self.tr.write_line(f"  {n} test{'s' if n != 1 else ''} collected")

    def pytest_runtest_logstart(self, nodeid: str, location: tuple[str, int | None, str]) -> None:
        item = self.items.get(nodeid)
        if item is None:
            return
        group = _group(item)
        if group != self.group:
            self.group = group
            self.tr.write_line("")
            self.tr.write_line(f"  {group}", bold=True)
        self.status[nodeid] = "PASS"
        self.seconds[nodeid] = 0.0
        if self.tr.isatty:
            self.tr.write(f"  {'RUN':<4} ", **MARKUP["RUN"])
            self.tr.write(_label(item))
            self.tr.flush()

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        nid = report.nodeid
        if nid not in self.status:
            return
        self.seconds[nid] += report.duration
        if self.status[nid] in ("FAIL", "XPASS"):
            return  # first failure wins; a later teardown error does not hide it
        if report.failed:
            self.status[nid] = "FAIL"
            self.reason[nid] = _reason(report)
        elif report.skipped:
            self.status[nid] = "XFAIL" if hasattr(report, "wasxfail") else "SKIP"
            self.reason[nid] = _reason(report) if not hasattr(report, "wasxfail") else ""
        elif report.when == "call" and hasattr(report, "wasxfail"):
            self.status[nid] = "XPASS"

    def pytest_runtest_logfinish(self, nodeid: str, location: tuple[str, int | None, str]) -> None:
        item = self.items.get(nodeid)
        if item is None or nodeid not in self.status:
            return
        status = self.status[nodeid]
        if self.tr.isatty:
            self.tr.write("\r")
        self.tr.write(f"  {status:<4} ", **MARKUP[status])
        self.tr.write(f"{_label(item):<59}{self.seconds[nodeid]:8.2f} s\n")
        reason = self.reason.get(nodeid)
        if reason:
            self.tr.write_line(f"         -> {reason}", light=True)
        self.tr.flush()


def register(config: pytest.Config) -> None:
    """Install the plugin (call from pytest_configure)."""
    config.pluginmanager.register(LiveReport(config), "vv-live-report")
