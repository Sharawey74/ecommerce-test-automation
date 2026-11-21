# E-commerce test automation

Software verification and validation course project.

- **Functional tests:** 5 scenarios × 5 test cases on [Automation Exercise](https://automationexercise.com), a shop published for automation practice: login, search and filter, cart, checkout, order confirmation. Selenium 4 + pytest, one browser, one test at a time.
- **Page load per test case:** read from the browser's Navigation Timing inside the same tests and written to `reports/timing.csv`. Recorded, never asserted.
- **Load and stress tests:** Apache JMeter on [Grafana QuickPizza](https://quickpizza.grafana.com), a public demo app Grafana provides for small-scale performance testing. Stress test steps up to 200 users, capped at 100 requests/second.

## How the framework works

| Brief item | Here |
| --- | --- |
| Pages (POM) | `src/vv/pages/`: one class per page, locators and actions only, no assertions |
| Tests | `tests/functional/test_ts<n>_*.py`: one class per scenario, one test per TC, `@pytest.mark.req("REQ-xx")` |
| Utils, WebDriverManager | `src/vv/utils/driver_factory.py`: Chrome through Selenium Manager (built into Selenium 4) |
| Setup / teardown | pytest fixtures with `yield`: `driver` (browser per test), `user` (account created through the site's API, deleted after), `logged_in` |
| Waits | Explicit waits only (`WebDriverWait`); implicit wait is 0 |
| Site down | `guard` turns an HTTP 5xx or blank page into a **skip**, never a failure |
| Logging | `reports/run.log` |
| Reports | `reports/functional.html` (pytest-html), `reports/junit.xml` (JUnit XML), screenshot of every failure in `reports/screenshots/` |

Test accounts use `vv-<uuid>@example.com` and a generated password; payment uses an invented test card from `src/vv/config.py`. No real personal data.

## Setup

Needs Python 3.10+, Google Chrome, Java 21 and JMeter 5.6.3 on `PATH`. Packages install into the system Python; there is no virtual environment.

```powershell
python -m pip install -r requirements-dev.txt
```

## Run

Framework self-tests (local pages only, no site traffic):

```powershell
python -m pytest tests/unit
```

Functional suite (one test at a time; never in parallel or CI, the site answers bursts with HTTP 503). Set `HEADLESS=1` to hide the browser.

```powershell
python -m pytest tests/functional -m functional --html=reports/functional.html --self-contained-html --junitxml=reports/junit.xml
```

One test case, e.g. the TC1.2 smoke test:

```powershell
python -m pytest tests/functional -m functional -k tc1_2
```

Load test from the terminal:

```powershell
jmeter -n -t jmeter/stress.jmx -l reports/stress.jtl -e -o reports/stress-html
```

Lint and type check:

```powershell
python -m ruff check . ; python -m ruff format --check . ; python -m mypy src tests
```

## Layout

| Path | Contents |
| --- | --- |
| `src/vv/config.py` | Base URL, timeouts, page-load thresholds, test card |
| `src/vv/pages` | Pages: page objects (POM) |
| `src/vv/utils` | Utils: driver factory, guard, page timer, timing CSV, logging, test-account API |
| `tests/functional` | Tests: the 25 test cases, one class per scenario |
| `tests/unit` | Framework self-tests (no site traffic) |
| `jmeter/` | JMeter plans and CSV data |
| `scripts/` | Run and check scripts |
| `CLAUDE.md` | Working instructions for this repository |

## Screenshots

Final runs are copied into `evidence/` at the end of the project:

| What | File |
| --- | --- |
| pytest-html report | `evidence/functional/report.png` |
| A failed test with its screenshot | `evidence/functional/screenshots/` |
| JMeter plans and results (GUI) | `evidence/jmeter/screenshots/<plan>-<view>.png` |
