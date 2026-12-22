---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Draft a design doc for a nightly export of bed occupancy to the finance warehouse. Facts: it runs at 02:00, writes one row per unit per day, goes through the integration queue, and retries three times before it alerts. Finance owns the warehouse table. Dana Whitfield owns the design. I can't answer questions right now, so leave anything else as an open question. The vault is in vault/.

Input files: vault/
