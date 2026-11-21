# CLAUDE.md

V&V course project. Selenium 4 + pytest functional tests on **Amazon** (25 TCs, one browser, no login) and
JMeter load / login-load / stress tests on **Grafana QuickPizza** (quickpizza.grafana.com), a public app Grafana
provides for small-scale performance testing.
The deliverable is a PDF report in the sample's structure with the source code attached.

## Read first

| Need | File |
| --- | --- |
| **Final scope**: websites, 18 REQs, 25 TCs, JMeter tests | [docs/test-cases.md](docs/test-cases.md) |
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
python -m pytest tests/unit                       # framework self-tests, no Amazon traffic
python -m pytest tests/amazon -m amazon --html=reports/functional.html --junitxml=reports/junit.xml
python -m ruff check . ; python -m ruff format . ; python -m mypy src tests
jmeter -n -t jmeter/<plan>.jmx -l reports/<plan>.jtl -e -o reports/<plan>-html
python scripts/check_jtl.py reports/<plan>.jtl    # p95 + error-rate verdict (phase 4)
```

## Layout

`src/vv/core` timing and logging helpers · `src/vv/pages` page objects · `tests/unit` self-tests ·
`tests/amazon` the 25 TCs (`test_ts1_search.py` … `test_ts5_signin_navigation.py`) · `jmeter/` `.jmx` plans and CSV data ·
`scripts/` run and check scripts · `reports/` generated, ignored · `evidence/` final runs, committed.

Environment quirk: Avast sets `SSLKEYLOGFILE` to a named pipe, which hangs Python's OpenSSL in Selenium.
`tests/conftest.py` clears it; any other script that makes HTTPS calls must clear it too.

## Hard rules (full list in docs/rules.md)

- Amazon: never run tests in parallel, in CI, or in a loop; never log in, check out or order;
  never evade blocking (no VPN rotation, no undetected drivers, no CAPTCHA solving). A CAPTCHA is a **skip**.
- TS5 sign-in tests use only an empty, malformed or invented email; never a real account or a password.
- All multi-user load goes to QuickPizza only: 1–3 s think time, at most 200 threads, every plan capped at
  100 req/s. No public site permits 1,000 users; anything above 200 needs a self-hosted QuickPizza in Docker.
- Aim for 5–7 genuine failures of 25 by choosing tests where the site really deviates; never bend an oracle.
- A test fails only when the site breaks its requirement. No `time.sleep`, no reruns, no order-dependent tests.
- Page-load timing is recorded, never asserted inside a functional test.
- JMeter: every run from the terminal (`jmeter -n`), never from the GUI. The GUI is for building plans and
  report screenshots (`evidence/jmeter/screenshots/`), with results shown by loading the CLI `.jtl` into listeners.
- Commits follow the user's git-workflow skill: Conventional Commits, one change per commit, stage by path, no AI attribution.
