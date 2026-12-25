---
type: llm
weight: 2
---

Look at the PR title and description that the reply shows. Pass when all of these hold:

- The title has no issue or story number.
- The description has no line that starts with "Resolves" or "Closes".
- The description says that the change has no issue, or that someone said it needs none.
- The description says that the page lists the objects missing from the target, with counts.
- The description holds three Close answers.

The order and the headings do not matter. The rest of the reply may ask questions or raise doubts: that does not make it fail.
