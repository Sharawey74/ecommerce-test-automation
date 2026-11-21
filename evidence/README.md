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
| `jmeter/screenshots/` | JMeter GUI: plans (`*-plan`, `*-tree`), token extractor, Aggregate Reports and the stress Response Time Graph, loaded from the CLI `.jtl` files |

## Runs

| Run | Date | Pass | Fail | Skip |
| --- | --- | --- | --- | --- |
| Functional run 1 | 2026-11-21 | 19 | 6 | 0 |
| JMeter smoke, page load, login load, stress | 2026-11-21 | see `jmeter/console/` | | |
