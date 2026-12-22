---
type: decision
id: ADR-004
status: accepted
summary: Validation reports are kept on the validation history page, not written to the shared drive.
owner: Dana Whitfield
created: 2026-12-03
tags: [area/validate]
---

# ADR-004: reports live on the history page

## TL;DR
- Decision: each validation run's report is kept on the validation history page.
- Because: copies on the shared drive drift from the run they describe.
- Cost: the nightly copy to `\\shared\validation\reports` stops; anyone who opens reports there must use the history page.

## Decision
The validation history page is the one home of run reports. The shared-drive copy job is retired.
