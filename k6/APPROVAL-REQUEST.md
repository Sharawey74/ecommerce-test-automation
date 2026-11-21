# Load-test approval request (template)

Send one per site. Fill in the `[[…]]` fields. Keep the reply: its reference goes into `-ApprovalRef`.

**To:** [[QuickPizza: Grafana Labs, via github.com/grafana/quickpizza issues or Grafana support]]
[[eBay: eBay Developers Program support / security team]]

**Subject:** Request for permission: small university load test on [[site]]

---

Hello,

We are students of [[course name]] at [[university]], doing a Software Verification & Validation
project. We would like your written permission to run one load test and one stress test against
[[site URL]] with the open-source tool k6.

| | Load test | Stress test |
| --- | --- | --- |
| Peak virtual users | 500 | 50 → 100 → 200 → 300 → 400 → 500 in steps |
| Duration | 8 minutes (2 min ramp-up, 5 min hold, 1 min ramp-down) | about 16 minutes |
| Request rate | at most [[100]] requests/second in total | at most [[100]] requests/second |
| Pages requested | [[QuickPizza: /, /api/config, /api/quotes, /api/tools, POST /api/pizza]] [[eBay: home page, a keyword search, the Electronics category page]] | same |
| Not done | no login, no purchases, no bids, no form posts besides the above; no scraping or data storage | same |
| Pauses | 1–3 seconds between requests per user | same |
| Automatic stop | the test stops itself if more than 10 % of requests fail | same |
| Source | one computer, IP address [[your public IP]], User-Agent `vv-course-loadtest/1.0 (<your reference>)` | same |
| Proposed time | [[date]], [[time window with time zone]], or any window you prefer | same |

We will send you the results if you wish, and we will stop immediately if you ask us to.
Contact during the test: [[name, e-mail, phone]].

Could you confirm whether this is allowed, and if so the date, time window, maximum number of users
and maximum request rate we should keep to?

Thank you,
[[names]]
