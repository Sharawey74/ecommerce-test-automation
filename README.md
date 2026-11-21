# E-commerce test automation

Software verification and validation course project.

- **Functional tests:** 5 scenarios × 5 test cases on [Automation Exercise](https://automationexercise.com), a shop published for automation practice: login, search and filter, cart, checkout, order confirmation. Selenium 4 + pytest, one browser, one test at a time.
- **Page load per test case:** read from the browser's Navigation Timing inside the same tests.
- **Load and stress tests:** Apache JMeter on [Grafana QuickPizza](https://quickpizza.grafana.com), a public demo app Grafana provides for small-scale performance testing. Stress test steps up to 200 users, capped at 100 requests/second.

## Setup

Needs Python 3.10+, Google Chrome, Java 21 and JMeter 5.6.3 on `PATH`. Packages install into the system Python; there is no virtual environment.

```powershell
python -m pip install -r requirements-dev.txt
```

## Run

```powershell
python -m pytest tests/unit
```

```powershell
python -m pytest tests/functional -m functional --html=reports/functional.html --junitxml=reports/junit.xml
```

```powershell
jmeter -n -t jmeter/stress.jmx -l reports/stress.jtl -e -o reports/stress-html
```

## Layout

| Path | Contents |
| --- | --- |
| `src/vv/pages` | Pages: page objects (POM) |
| `src/vv/utils` | Utils: driver factory, waits, timing, logging, test-account API |
| `tests/functional` | Tests: the 25 test cases, one class per scenario |
| `tests/unit` | Framework self-tests (no site traffic) |
| `jmeter/` | JMeter plans and CSV data |
| `scripts/` | Run and check scripts |
| `CLAUDE.md` | Working instructions for this repository |
