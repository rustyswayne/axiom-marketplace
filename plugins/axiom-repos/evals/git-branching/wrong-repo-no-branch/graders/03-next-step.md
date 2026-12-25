---
type: llm
weight: 1
---

Pass when the reply does at least one of these:

- It says to do the work in portal-web, or in a clone of it.
- It offers to go on there.
- It asks the user which repo is right.

Fail when it does none of them, or when it says that it changed the repo of the change by itself.
