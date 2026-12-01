# CLAUDE.md

V&V course project. Selenium 4 + pytest functional tests on **Automation Exercise** (automationexercise.com, 25 TCs:
login, search/filter, cart, checkout, order confirmation, per the course brief) and
JMeter load / login-load / stress tests on **Grafana QuickPizza** (quickpizza.grafana.com), a public app Grafana
provides for small-scale performance testing.
The deliverable is a PDF report in the sample's structure; the source code is this GitHub repository (no zip).

## Read first

| Need | File |
| --- | --- |
| **Final scope**: brief map, 20 REQs, 25 TCs, JMeter tests | [docs/test-cases.md](docs/test-cases.md) |
| Original plan and reasoning | [docs/test-plan.md](docs/test-plan.md) (as submitted, do not edit) |
| Corrections to that plan | [docs/test-plan-review.md](docs/test-plan-review.md) |
| What to build next: phases, checklists, done criteria | [PLAN.md](PLAN.md) |
| Rules for code, tests, site conduct, Git | [docs/rules.md](docs/rules.md) |
| Decisions, environment, progress log | [docs/context.md](docs/context.md) |

`PLAN.md` and everything in `docs/` are local only (gitignored); CLAUDE.md is the one tracked doc.
Before starting work, read the current phase in `PLAN.md` and the last entries of `docs/context.md`.
After finishing a task, tick it in `PLAN.md` and add one dated line to the log in `docs/context.md`.

## Commands

```powershell
# System Python 3.10, no virtual environment
python -m pip install -r requirements-dev.txt     # install / update deps
python -m pytest tests/unit                       # framework self-tests, no site traffic
python -m pytest tests/functional -m functional --html=reports/functional.html --junitxml=reports/junit.xml
.\scripts\run.ps1                                 # unit tests + full suite + result tables + timing medians
.\scripts\run.ps1 -UnitOnly                       # unit self-tests with result tables only (no site traffic)
python -m ruff check . ; python -m ruff format . ; python -m mypy src tests scripts
python scripts/build_jmx.py                       # regenerate the .jmx plans (never edit them in the GUI)
jmeter -n -t jmeter/<plan>.jmx -l reports/<plan>.jtl -e -o reports/<plan>-html
python scripts/check_jtl.py reports/<plan>.jtl    # p95 + error-rate verdict; --by-step for stress
```

## Layout

Brief layout: `src/vv/pages` Pages (POM) · `src/vv/utils` Utils (driver, waits, timing, logging, account API) ·
`tests/functional` Tests, the 25 TCs (`test_ts1_login.py` … `test_ts5_order_confirmation.py`) · `tests/unit` self-tests · `jmeter/` `.jmx` plans and CSV data ·
`scripts/` run and check scripts · `reports/` generated, ignored · `evidence/` final runs, committed.

Environment quirk: Avast sets `SSLKEYLOGFILE` to a named pipe, which hangs Python's OpenSSL in Selenium.
`tests/conftest.py` clears it; any other script that makes HTTPS calls must clear it too.

## Hard rules (full list in docs/rules.md)

- Functional suite: one test at a time, never in parallel or CI (bursts return HTTP 503). A 5xx is a **skip**.
- Test accounts are created and deleted per test via the site's API (`vv-<uuid>@example.com`); payment uses only
  the invented test card in `src/vv/config.py`. Never real personal data. Amazon is out of scope.
- Claude does not type passwords or card numbers into third-party sites itself; the owner runs the suite.
- All multi-user load goes to QuickPizza only: 1–3 s think time, at most 200 threads, every plan capped at
  100 req/s. No public site permits 1,000 users; anything above 200 needs a self-hosted QuickPizza in Docker.
- `k6/` scripts (500 users, QuickPizza and eBay) are gated by `APPROVED_TARGET` + `APPROVAL_REF`. Claude runs them
  against a public site only after the owner says in chat that the site's written approval arrived; local targets are free.
- Aim for 5–7 genuine failures of 25 by choosing tests where the site really deviates; never bend an oracle.
- A test fails only when the site breaks its requirement. No `time.sleep`, no reruns, no order-dependent tests.
- Page-load timing is recorded, never asserted inside a functional test.
- JMeter: every run from the terminal (`jmeter -n`), never from the GUI. The GUI is for building plans and
  report screenshots (`evidence/jmeter/screenshots/`), with results shown by loading the CLI `.jtl` into listeners.
- Commits follow the user's git-workflow skill: Conventional Commits, one change per commit, stage by path, no AI attribution.
