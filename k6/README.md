# k6 load and stress scripts (500 virtual users)

**Status:** QuickPizza load and stress run 2026-11-21 (both pass). eBay: smoke only, blocked with HTTP 403.

These scripts send load only to a target whose owner has approved it in writing,
or to a self-hosted copy on this machine. Without that, every script stops in k6's init stage and
sends **zero requests** (`REFUSED: … needs the owner's written approval`).

| Script | Target | Profile |
| --- | --- | --- |
| `quickpizza-load.js` | QuickPizza (default `https://quickpizza.grafana.com`) | ramp 2 min to 500 users, hold 5 min, ramp down 1 min |
| `quickpizza-stress.js` | QuickPizza | steps 50 → 100 → 200 → 300 → 400 → 500 users, 30 s ramp + 2 min each |
| `ebay-load.js` | eBay (default `https://www.ebay.com`) | as the QuickPizza load test |
| `ebay-stress.js` | eBay | as the QuickPizza stress test |

Flows (`lib/flows.js`):
- **QuickPizza:** home → `/api/config` → `/api/quotes` → `/api/tools` → `POST /api/pizza` (anonymous
  token), the same flow as the JMeter plans.
- **eBay:** home → keyword search → Electronics category. Public pages only; no login, cart or bids.

## Built-in safety

| Control | Default | Where |
| --- | --- | --- |
| Approval gate | `APPROVED_TARGET` must equal the script's target and `APPROVAL_REF` must be set; local targets exempt | `lib/guard.js` |
| Request-rate cap | `MAX_RPS=100` requests/second for the whole test (k6 `rps`) | `lib/profile.js` |
| Think time | 1–3 s random between requests | `lib/profile.js` |
| Abort rule | stop if > 10 % of requests fail (evaluated after 30 s) | `lib/profile.js` |
| Identification | User-Agent `vv-course-loadtest/1.0 (<approval ref>)` | `lib/profile.js` |

With 1–3 s think time, 500 users would try ~250 req/s; the 100 req/s cap holds them back. Raise
`MAX_RPS` only to the figure the owner approved.

**Pass criteria:** p95 < 2,000 ms, < 1 % failed requests, > 99 % checks (status + expected text).

## Commands (repository root, PowerShell)

```powershell
# check a script's options without sending any request
k6 inspect -e APPROVED_TARGET=quickpizza -e APPROVAL_REF=check k6/quickpizza-stress.js

# self-hosted QuickPizza (no approval needed): start it, then smoke, then the real run
docker run --rm -d -p 3333:3333 --name quickpizza ghcr.io/grafana/quickpizza-local:latest
.\scripts\k6.ps1 -Script quickpizza-stress -BaseUrl http://localhost:3333 -Smoke
.\scripts\k6.ps1 -Script quickpizza-stress -BaseUrl http://localhost:3333

# public targets: ONLY after the owner's written approval, with its reference
.\scripts\k6.ps1 -Script quickpizza-load -ApprovedTarget quickpizza -ApprovalRef "Grafana e-mail 2026-12-01"
.\scripts\k6.ps1 -Script ebay-stress -ApprovedTarget ebay -ApprovalRef "eBay ticket 12345" -MaxRps 50
```

`scripts/k6.ps1` clears Avast's `SSLKEYLOGFILE`, runs k6 directly in the console (k6's own live bar
and end-of-test summary; piping through `Tee-Object` would garble it), and writes
`reports/k6-<script>.html` (k6 web dashboard) and `reports/k6-<script>-summary.json`.
Options: `-PeakVus` (default 500), `-MaxRps` (default 100), `-BaseUrl`, `-Smoke`.
Fine-tuning with `k6 run -e …`: `RAMP`, `HOLD`, `STEPS` (e.g. `50,100,250,500`), `STEP_HOLD`.

## Before running against a public site

1. Send the request in `APPROVAL-REQUEST.md` and wait for a written yes that names the date, time
   window, peak users and request rate.
2. Run the smoke test first (`-Smoke`, 1 user) against the approved target.
3. Run inside the approved window only; stay at or below the approved users and `MAX_RPS`.
4. Stop at once (Ctrl+C) if the owner asks, or if errors climb; the abort rule also stops at > 10 %.
