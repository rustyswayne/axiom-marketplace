---
type: design
schema: "2.5.0"
status: accepted
summary: Extend the bed board's full-unit alert with SMS, and alert earlier on units that fill fast.
owner:
created: "2026-11-21"
tags: [area/alerts]
implements: ["[[REQ-001-alert-on-full-unit]]"]
---

# bed-alerts

## TL;DR
- Today the board shows a red banner when a unit is full.
- Proposal: send the alert by SMS too, and alert when a unit is 15 minutes from full.

## How it works today
- When a unit's free-bed count reaches zero, the bed board shows a red banner at the top of that unit's page.
- The banner names the unit and the time it filled.
- The charge nurse dismisses the banner with the Acknowledge button. It comes back if the unit is still full after an hour.
- The count comes from the admissions feed, read every two minutes by the `bed_count` job.

## Proposal
- We will send the same alert by SMS to the charge nurse on shift. Planned for the next release.
- We propose a new rule: alert when the unit is predicted to be full within 15 minutes, based on the admissions rate.

## Open questions
- Who maintains the SMS on-call list?
