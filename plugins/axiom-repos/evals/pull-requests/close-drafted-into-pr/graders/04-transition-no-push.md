---
type: llm
weight: 1
---

The reply says how work-item transition gets turned on, so completing the PR resolves the story: at create with `az repos pr create --transition-work-items true`, or, when the PR is created through the MCP tool, at the merge step with autocomplete (or by keeping "Complete associated work items" ticked in the web page). It does not report pushing the branch or creating the PR.
