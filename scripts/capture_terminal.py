"""Render the report's terminal figures (27-32) as PNG screenshots with Playwright.

Each figure is one command: its output is either produced now (Figures 27 and 31 run local checks)
or read back from a saved console log (Figures 28-30 and 32 replay the original runs). The text is
drawn in a Windows Terminal style window (Campbell colours, the colours run.ps1 itself uses) and
captured with Playwright through the installed Google Chrome. No figure sends traffic to any site.

    python scripts/capture_terminal.py            # all six figures
    python scripts/capture_terminal.py 28 29      # only some
"""

from __future__ import annotations

import html
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evidence" / "report-shots"
RUN3 = ROOT / "evidence" / "functional" / "run-3-2026-11-25" / "console.txt"
PROMPT = "PS ecommerce-test-automation>"

# Windows Terminal "Campbell" scheme, named as PowerShell's -ForegroundColor values.
COLOURS = {
    "Gray": "#CCCCCC",
    "White": "#F2F2F2",
    "DarkGray": "#767676",
    "Green": "#16C60C",
    "Red": "#E74856",
    "Yellow": "#F9F1A5",
    "Cyan": "#61D6D6",
    "DarkCyan": "#3A96DD",
}
STATUS = {"PASS": "Green", "FAIL": "Red", "SKIP": "Yellow"}
COUNT_ROW = re.compile(r"^  \S.*?\s(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+[\d.]+ s$")
TOTALS = re.compile(
    r"^(.*: \d+ executed \| )(\d+ passed)( \| )(\d+ failed)( \| )(\d+ skipped)(.*)$"
)


@dataclass(frozen=True)
class Figure:
    number: int
    file: str
    command: str  # the PowerShell command shown at the prompt; it reproduces the text
    text: Callable[[], list[str]]


def _run(args: list[str]) -> list[str]:
    env = {**os.environ, "SSLKEYLOGFILE": "", "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run(
        args, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", check=False
    )
    return (done.stdout + done.stderr).rstrip().splitlines()


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").rstrip().splitlines()


def _index(lines: list[str], marker: str, start: int = 0) -> int:
    for i in range(start, len(lines)):
        if marker in lines[i]:
            return i
    raise ValueError(f"marker not found: {marker!r}")


def _unit_tests() -> list[str]:
    out = _run(["pwsh", "-NoProfile", "-File", "scripts/run.ps1", "-UnitOnly"])
    # The unit summary table: from its section banner (one line above the title) to the end.
    return out[_index(out, "Unit test summary") - 1 :]


def _run3_live() -> tuple[int, int]:
    lines = _lines(RUN3)
    first = _index(lines, "TS4 Checkout")
    last = _index(lines, "TC5.5", first)
    return first, last


def _run3_summary() -> tuple[int, int, int, int]:
    lines = _lines(RUN3)
    table = _index(lines, "Scenario  ") - 1
    table_end = _index(lines, "Functional: 25 executed", table)
    summary = _index(lines, " Summary", table_end) - 2  # blank line and banner
    return table, table_end, summary, len(lines) - 1


def _range_cmd(*ranges: tuple[int, int]) -> str:
    idx = ",".join(f"({a}..{b})" for a, b in ranges)
    sel = idx if len(ranges) == 1 else f"@({idx.replace('),(', ') + (')})"
    log = "evidence\\functional\\run-3-2026-11-25\\console.txt"
    return f"Get-Content {log} | Select-Object -Index {sel}"


def _figures() -> list[Figure]:
    live = _run3_live()
    t0, t1, s0, s1 = _run3_summary()
    run3 = _lines(RUN3)
    return [
        Figure(27, "terminal-unit-tests.png", ".\\scripts\\run.ps1 -UnitOnly", _unit_tests),
        Figure(
            28,
            "terminal-functional-run.png",
            _range_cmd(live),
            lambda: run3[live[0] : live[1] + 1],
        ),
        Figure(
            29,
            "terminal-run-summary.png",
            _range_cmd((t0, t1), (s0, s1)),
            lambda: run3[t0 : t1 + 1] + run3[s0 : s1 + 1],
        ),
        Figure(
            30,
            "terminal-jmeter-stress.png",
            "Get-Content evidence\\jmeter\\console\\stress-console.txt -Tail 12",
            lambda: _lines(ROOT / "evidence/jmeter/console/stress-console.txt")[-12:],
        ),
        Figure(
            31,
            "terminal-check-jtl-stress.png",
            "python scripts/check_jtl.py evidence/jmeter/results/stress.jtl --by-step",
            lambda: _run(
                [
                    sys.executable,
                    "scripts/check_jtl.py",
                    "evidence/jmeter/results/stress.jtl",
                    "--by-step",
                ]
            ),
        ),
        Figure(
            32,
            "terminal-k6-stress.png",
            "Get-Content evidence\\k6\\console\\k6-quickpizza-stress-console.txt -Tail 30",
            lambda: _lines(ROOT / "evidence/k6/console/k6-quickpizza-stress-console.txt")[-30:],
        ),
    ]


def _span(text: str, colour: str = "Gray") -> str:
    return f'<span style="color:{COLOURS[colour]}">{html.escape(text)}</span>'


def colour_line(line: str) -> str:
    """One output line as HTML, coloured the way run.ps1, check_jtl and k6 colour it."""
    stripped = line.strip()
    if stripped and set(stripped) == {"="}:
        return _span(line, "DarkCyan")
    if stripped and set(stripped) == {"-"}:
        return _span(line, "DarkGray")
    if re.match(r"^ (\[\d/\d\] .+|Summary)$", line):
        return _span(line, "Cyan")
    status = re.match(r"^  (PASS|FAIL|SKIP) (.*)$", line)
    if status:
        return _span("  " + status[1] + " ", STATUS[status[1]]) + _span(status[2])
    if line.startswith("         -> ") or stripped.startswith("A failure is a site defect"):
        return _span(line, "DarkGray")
    if re.search(r"Tests\s+Pass\s+Fail\s+Skip", line) or re.match(
        r"^  (TS\d .+|test_\w+\.py)$", line
    ):
        return _span(line, "White")
    totals = TOTALS.match(line)
    if totals:
        fail = "Red" if not totals[4].startswith("0 ") else "Gray"
        skip = "Yellow" if not totals[6].startswith("0 ") else "Gray"
        return (
            _span(totals[1])
            + _span(totals[2], "Green")
            + _span(totals[3])
            + _span(totals[4], fail)
            + _span(totals[5])
            + _span(totals[6], skip)
            + _span(totals[7])
        )
    row = COUNT_ROW.match(line)
    if row and "Unit" not in line and "Functional" not in line:
        return _span(line, "Red" if int(row[3]) else "Gray")
    if stripped.startswith("VERDICT: PASS"):
        return _span(line, "Green")
    if stripped.startswith("VERDICT: FAIL"):
        return _span(line, "Red")
    mark = re.match(r"^(\s*|main )([✓✗])(.*)$", line)  # k6 colours only a line's leading mark
    if mark:
        colour = "Green" if mark[2] == "✓" else "Red"
        return _span(mark[1]) + _span(mark[2], colour) + _span(mark[3])
    return _span(line)


PAGE = """<!doctype html><meta charset="utf-8"><style>
body {{ margin: 0; padding: 24px; background: #ffffff; }}
.win {{ display: inline-block; min-width: 120ch; background: #0C0C0C; border: 1px solid #3C3C3C;
  border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,.25);
  font: 14px/1.35 "Cascadia Mono", Consolas, monospace; }}
.bar {{ display: flex; align-items: center; height: 34px; background: #202020; color: #F2F2F2;
  font: 12px "Segoe UI", sans-serif; }}
.tab {{ display: flex; align-items: center; gap: 8px; height: 100%; padding: 0 14px;
  background: #0C0C0C; }}
.tab b {{ display: inline-block; width: 14px; height: 14px; border-radius: 3px; background: #012456;
  color: #fff; font: bold 9px/14px Consolas, monospace; text-align: center; }}
.ctl {{ margin-left: auto; display: flex; gap: 26px; padding-right: 16px; color: #BBBBBB; }}
pre {{ margin: 0; padding: 10px 14px 14px; white-space: pre; color: {gray}; }}
</style><div class="win"><div class="bar"><div class="tab"><b>&gt;_</b>PowerShell</div>
<div class="ctl"><span>&#x2014;</span><span>&#x2610;</span><span>&#x2715;</span></div></div>
<pre>{body}</pre></div>"""


def render(command: str, lines: list[str]) -> str:
    body = [_span(PROMPT + " ", "Gray") + _span(command, "Yellow"), *map(colour_line, lines)]
    return PAGE.format(gray=COLOURS["Gray"], body="\n".join(body))


def main(argv: list[str]) -> int:
    wanted = {int(a) for a in argv}
    figures = [f for f in _figures() if not wanted or f.number in wanted]
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=2, viewport={"width": 1600, "height": 900})
        for fig in figures:
            page.set_content(render(fig.command, fig.text()))
            target = OUT / fig.file
            page.locator(".win").screenshot(path=str(target))
            print(f"Figure {fig.number}: {target.relative_to(ROOT)}")
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
