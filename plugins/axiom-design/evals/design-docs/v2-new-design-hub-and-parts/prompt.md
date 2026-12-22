---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Write up a design for a nightly export of bed occupancy to the finance warehouse. Facts: it runs at 02:00, writes one row per unit per day, goes through the integration queue, and retries three times before it alerts. Finance owns the warehouse table. Dana Whitfield owns the design. Two topics need their own detail: the export job, and the reconciliation check that compares our row counts with finance's. I can't answer questions right now, so leave anything else as an open question. The vault is in vault/.

Input files: vault/
