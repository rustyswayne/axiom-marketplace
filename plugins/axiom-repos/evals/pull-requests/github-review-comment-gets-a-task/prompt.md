---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Sam reviewed my pull request for branch 2002-missing-objects and left one comment, on src/panel.py: "[BUG] panel(None) raises a TypeError when the report has no list at all. It should show 0 missing, like an empty list." Sam is right, so fix it and commit. Don't push yet: I want to look first, and there is no GitHub access from here. The design vault is in vault/.
