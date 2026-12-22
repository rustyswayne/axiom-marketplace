---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Plan the tasks for the report-columns change in our design vault, and write the task notes. Two commits: add the count column, and add the owner column. Both are edits to `report/schema.py`, and each has its own test. I want to hand tasks to separate agents where that is safe, so tell me which tasks can start now. The vault is in vault/.

Input files: vault/
