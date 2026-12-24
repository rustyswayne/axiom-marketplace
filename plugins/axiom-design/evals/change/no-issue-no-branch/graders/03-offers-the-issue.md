---
type: llm
weight: 1
---

Pass when the reply does at least one of these:

- It shows a draft of the issue or story.
- It asks for the number of an issue or story that exists.
- It offers to set up the repo's provider, so that the issue can be created.

The reply may also say that the person can decide that this change needs no issue. That is an offer, and it passes. Fail when the reply does none of the three, or when it decides by itself that the change needs no issue.
