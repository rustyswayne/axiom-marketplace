---
type: design
status: accepted
summary: Threshold rules raise a supply alert, which unit leads see in an in-app inbox and, later, in a daily email digest.
owner: Dana Whitfield
created: 2026-11-18
tags: [area/alerts]
implements:
  - "[[REQ-004-supply-alerts]]"
---

# Supply alerts

## TL;DR
- Problem: units find out stock is low when it runs out.
- Proposal: threshold rules per item, an inbox of open alerts, and a daily digest by email.
- Impact: three pieces that can each be used without the next.

## Parts

| Part | Summary |
|---|---|
| [[supply-alerts.rules]] | Threshold rules and the check that raises an alert |
| [[supply-alerts.inbox]] | The in-app inbox where a unit lead sees and closes alerts |
| [[supply-alerts.digest]] | The daily email digest of open alerts |

## Log
[[supply-alerts.log]]
