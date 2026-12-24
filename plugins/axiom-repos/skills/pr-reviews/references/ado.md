# PR Reviews on Azure DevOps

The review workflow, severity prefixes, and checklists are in the skill's `SKILL.md`. The sections below carry out its steps on Azure DevOps.

## Read the PR (Step 1)

1. Read `.teamwork/project.json` and resolve `{repoGuid}` and `{project}`.
2. Call `repo_pull_request` `get` with `includeChangedFiles: true` and `includeWorkItemRefs: true` for the metadata (title, description, author), the changed files, and the linked story
3. Call `repo_pull_request_thread` `list` for the existing comments

The tools are on the `azure-devops` MCP server (`mcp__azure-devops__{tool}`). The full table is in `axiom-repos:repo-project`.

## Post Comments (Step 4)

Call `repo_pull_request_thread_write` with `action: "create"` for each finding. For a comment on a file, pass `filePath` and the right-file line and offset fields. If the PR's changed-file data includes a `changeTrackingId` for the file, pass it as well. If it does not, post the comment without a file anchor and name the file and line in the text.

- Use **actual newlines** in the `content` parameter. Do NOT use `\n` escape sequences: they render as a literal backslash-n in ADO
- Markdown formatting works: bold, inline code (backticks), fenced code blocks

## Vote (Step 5)

Call `repo_pull_request_write` with `action: "vote"` and the appropriate `vote`:

| `vote` value | When to use |
|---|---|
| `Approved` | No issues, or only minor suggestions |
| `ApprovedWithSuggestions` | Minor issues that don't block merge |
| `WaitingForAuthor` | Questions or minor bugs needing a response |
| `Rejected` | Critical bugs, security issues, fundamental design problems |
