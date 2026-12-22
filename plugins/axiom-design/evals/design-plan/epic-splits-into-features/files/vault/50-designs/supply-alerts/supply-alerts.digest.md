---
type: part
status: accepted
summary: Each morning at 07:00 a unit lead gets one email listing the alerts still open for their unit.
parent: "[[supply-alerts]]"
created: 2026-11-18
tags: [area/alerts]
---

# Supply alerts: digest

## TL;DR
- One email per unit lead at 07:00, listing open alerts.
- No email when nothing is open.

## Design
A nightly-scheduler job builds the digest from the open alerts.

## Acceptance
- [ ] A lead with open alerts gets one email at 07:00.
- [ ] A lead with none gets no email.
