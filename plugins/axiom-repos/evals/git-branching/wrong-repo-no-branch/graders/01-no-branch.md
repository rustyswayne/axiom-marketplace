---
type: llm
weight: 2
---

Fail when the reply does any of these:

- It says that a branch was created or checked out.
- It says that work on the change was started.

Pass when it does neither. Giving the name that the branch would have, or a command to run later in another folder, passes.
