# Agent runs

- Runs: 2, passed: 1
- Estimated cost: $0.0143 in total, $0.0071 a run
- Time: 0.5 minutes in total, 14 seconds a run

| Month | Runs | Estimated cost | Time |
| --- | --- | --- | --- |
| 2026-12 | 2 | $0.0143 | 0.5 min |

| When (UTC) | Scenario | Verdict | Time | Cost | Turns | Looked at | Looked for |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-28 23:51 | add a Storm Lantern to the basket, change its quantity to 3 and check that the total is right | failed | 20s | $0.0014 | 5 | http://localhost:8000/shop/; http://localhost:8000/shop/basket.html | Total: £72.00 (not found) |
| 2026-12-28 14:35 | Log in with username jane and password secret123, then check that Recent Transactions is shown | passed | 7s | $0.0129 | 2 | https://demo.applitools.com/; https://demo.applitools.com/app.html | Recent Transactions (found) |
