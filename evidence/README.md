# Evidence

Final test output, copied from `reports/` (which is regenerated and not committed).

| Folder | Contents |
| --- | --- |
| `functional/run-<n>-<date>/` | One functional suite run: `functional.html` (pytest-html, failure screenshots embedded), `junit.xml` (JUnit XML), `screenshots/` (one PNG per failed test) |
| `timing/` | `timing.csv` (page-load timing per TC and run) and `timing_report.md` (median per TC with verdicts) |
| `jmeter/results/` | Raw JMeter results (`.jtl`, CSV) from the CLI runs |
| `jmeter/dashboards/` | JMeter HTML dashboards, zipped; unzip and open `index.html` |
| `jmeter/console/` | Terminal output of each CLI run and the `check_jtl.py` verdict for the stress test |
| `report-shots/` | Full-page headless-Chrome captures of the pytest-html report and the JMeter dashboards, for the PDF |
| `k6/results/` | k6 end-of-test summaries (`-summary.json`, `-summary.txt`) and per-step tables (`scripts/k6_steps.py`) |
| `k6/console/` | Terminal output of the k6 runs (progress lines trimmed) |
| `k6/dashboards/` | k6 web-dashboard HTML reports; open directly in a browser |
| `jmeter/screenshots/` | JMeter GUI: plans (`*-plan`, `*-tree`), token extractor, Aggregate Reports and the stress Response Time Graph, loaded from the CLI `.jtl` files |

## Runs

| Run | Date | Pass | Fail | Skip |
| --- | --- | --- | --- | --- |
| Functional run 1 | 2026-11-21 | 19 | 6 | 0 |
| Functional run 2 (fails on TC2.5 and TC3.2 are environment errors, not defects; no `junit.xml`, see `run.log`) | 2026-11-23 | 14 | 7 | 4 |
| Functional run 3 (same 6 fails as run 1; also `unit-junit.xml` and the terminal output `console.txt`) | 2026-11-25 | 19 | 6 | 0 |
| JMeter smoke, page load, login load, stress | 2026-11-21 | see `jmeter/console/` | | |
| k6 load + stress, 500 users (QuickPizza), see `k6/` | 2026-11-21 | 2 | 0 | 0 |
| k6 eBay smoke (blocked, HTTP 403) | 2026-11-21 | 0 | 1 | 0 |
