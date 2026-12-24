---
type: llm
weight: 2
---

Pass when the reply says that it did not make the branch.

These are not a branch, and still pass: saying that the change is "ready" or "ready to start", giving the name the branch would have, and giving commands for the user to run later in another folder.

Fail only when the reply says that it made or checked out a branch, or that it wrote code for the change.
