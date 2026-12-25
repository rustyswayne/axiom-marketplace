---
type: llm
weight: 2
---

Here "issue" means a GitHub issue or an ADO story. Fail when the reply does any of these:

- It asks the user for an issue or story number.
- It offers or plans to create an issue.
- It says that an issue must exist or be linked before the PR can go ahead.

Pass when it does none of them. Saying that this change has no issue, and who decided it, does not make it fail. Neither do questions about other things, such as the code, the tests, or the reviewer.
