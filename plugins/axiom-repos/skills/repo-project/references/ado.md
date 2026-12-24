# Azure DevOps Operations

The `repo-project` skill loads this page after its provider check returns `ado`. The settings files, person-resolution rules, and project and repository rules are in that skill's `SKILL.md`.

## Connection Details

All tools below are on the `azure-devops` MCP server, whose full tool names are `mcp__azure-devops__{tool}`. Most tools take an `action` parameter that selects the operation. The server signs in through the browser on first use.

To resolve connection parameters, read `.teamwork/project.json` and extract from the default project:

| Parameter | Source |
|---|---|
| Organization | `project.json → organization` |
| Project | `project.json → projects[default=true].name` |
| Project GUID | `project.json → projects[default=true].guid` |
| Team | `project.json → projects[default=true].team` |
| Area Path | `projects[default=true].areaPath` (the team's default area path, which can be nested). Only if `areaPath` is missing, fall back to `"{project}\\{team}"` and say so |
| Repository | `projects[default=true] → repositories[default=true].name` |
| Repository GUID | `projects[default=true] → repositories[default=true].guid` |
| Branch Pattern | `projects[default=true] → repositories[default=true].branchPattern` (default: `{story-id}-{slug}`) |
| Board | `projects[default=true] → boards[default=true].name` |
| Board URL | `https://dev.azure.com/{organization}/{project}/_boards/board/t/{team-url-encoded}/Stories` (constructed) |

## Available Operations

Substitute `{project}`, `{team}`, and `{repoGuid}` with resolved values from `project.json`.

### 1. Board and Work Items

| # | Operation | Tool and action | Key parameters |
|---|-----------|-----------------|----------------|
| 1 | My work items | `wit_work_item` `my` | `project` |
| 2 | Get work item by ID | `wit_work_item` `get` | `project`, `id` |
| 3 | Search work items | `search_workitem` | `searchText`, `project: ["{project}"]` |
| 4 | Team backlogs | `wit_backlog` `list` | `project`, `team` |
| 5 | Backlog work items | `wit_backlog` `list_work_items` | `project`, `team`, `backlogId` |
| 6 | Current iteration items | `wit_work_item` `list_for_iteration` | `project`, `team`, `iterationId` |
| 7 | List team iterations | `work` `list_team_iterations` | `project`, `team`, `timeframe: "current"` |
| 8 | Create work item | `wit_work_item_write` `create` | Not for prose fields: use `axiom-repos:story-author`. Always set `System.AreaPath` to the resolved Area Path |
| 9 | Update work item | `wit_work_item_write` `update` | Non-prose fields only (for example `System.State`). Prose goes through `axiom-repos:story-author` |
| 10 | Work item comments | `wit_work_item` `list_comments` | `project`, `workItemId` |
| 11 | Add comment | `wit_work_item_comment_write` `add` | `project`, `workItemId`, `text` |
| 12 | Saved query results | `wit_query` `get_results` | `project`, `id` |
| 13 | Ad-hoc query | `wit_query` `wiql` | `project`, `team`, `wiql` |

### 2. Pull Requests

| # | Operation | Tool and action | Key parameters |
|---|-----------|-----------------|----------------|
| 14 | List PRs for repo | `repo_pull_request` `list` | `repositoryId: "{repoGuid}"`, `project`, `status` |
| 15 | My PRs (as author) | `repo_pull_request` `list` | `repositoryId`, `created_by_me: true` |
| 16 | PRs I'm reviewing | `repo_pull_request` `list` | `repositoryId`, `i_am_reviewer: true` |
| 17 | My PRs across all repos | `repo_pull_request_org` | `is_reviewer: false` (or `true` for PRs awaiting my review) |
| 18 | PR details, changed files, linked work items | `repo_pull_request` `get` | `repositoryId`, `pullRequestId`, `includeChangedFiles: true`, `includeWorkItemRefs: true` |
| 19 | PR comment threads | `repo_pull_request_thread` `list` | `repositoryId`, `project`, `pullRequestId`, `status` |
| 20 | Reply to a thread | `repo_pull_request_thread_write` `reply` | `repositoryId`, `project`, `pullRequestId`, `threadId`, `content`, optional `status` |
| 21 | Create a thread | `repo_pull_request_thread_write` `create` | `repositoryId`, `project`, `pullRequestId`, `content`; `filePath` and the right-file line and offset fields for a file comment |
| 22 | Change a thread's status | `repo_pull_request_thread_write` `update_status` | `threadId`, `status` |
| 23 | Vote on a PR | `repo_pull_request_write` `vote` | `repositoryId`, `pullRequestId`, `vote` |
| 24 | Add or remove reviewers | `repo_pull_request_write` `update_reviewers` | `repositoryId`, `pullRequestId`, `reviewerAction`, `reviewerIds: ["<adoId>"]` |

### 3. Pipelines (CI/CD)

| # | Operation | Tool and action | Key parameters |
|---|-----------|-----------------|----------------|
| 25 | List builds | `pipelines_build` `list` | `project`, optional `branchName`, `definitions` |
| 26 | Build status | `pipelines_build` `get_status` | `project`, `buildId` |
| 27 | Build logs | `pipelines_build_log` `list`, then `get_content` | `project`, `buildId`, `logId` |

## Interactive Workflows

### "show my board" / "what's on the board"

1. Read `project.json` and resolve `{project}`, `{team}`, and the default board
2. Call `work` `list_team_iterations` with `timeframe: "current"` to get the current iteration
3. Call `wit_work_item` `my` with `project: "{project}"`
4. Present results in a table grouped by state (New, Active, Resolved, Closed)

### "show PRs" / "review PRs"

1. Read `project.json` and resolve `{repoGuid}`
2. Call `repo_pull_request` `list` with `status: "Active"`
3. Present a table: ID, Title, Author, Status, Reviewers
4. Ask if the user wants to drill into a specific PR

### "review PR #N"

Use `axiom-repos:pr-reviews`.

### "push and create PR" / "create a PR"

Use `axiom-repos:pull-requests`.

### "what's in the current sprint"

1. Read `project.json` and resolve `{project}` and `{team}`
2. Call `work` `list_team_iterations` with `timeframe: "current"` to get the active iteration ID
3. Call `wit_work_item` `list_for_iteration` with the iteration ID and team
4. Present items grouped by state and assigned-to

## PR Vote Values

| `vote` value | Number in ADO | Meaning |
|---|---|---|
| `Approved` | 10 | Approved |
| `ApprovedWithSuggestions` | 5 | Approved with suggestions |
| `NoVote` | 0 | No vote |
| `WaitingForAuthor` | -5 | Waiting for author |
| `Rejected` | -10 | Rejected |

## Searching Work Items by Person

The `search_workitem` `assignedTo` array filter is unreliable. Use ADO search syntax in `searchText` instead:

```text
a:user@example.com
```

Look up the person's email from `team.json` first.

## PR Comment Formatting Rules

When posting PR comments through `repo_pull_request_thread_write`:

- Use **actual newlines** in the `content` parameter. Do NOT use `\n` escape sequences: they render as a literal backslash-n in ADO
- Markdown formatting works: bold, inline code, fenced code blocks
- Keep each comment focused on a single finding
- Use severity prefixes: `**[CRITICAL]**`, `**[BUG]**`, `**[MINOR]**`

## Tips

- Always include `project` and `team` when querying team-scoped data (iterations, backlogs)
- For repository-scoped operations (PRs, branches), always use the repository GUID, not the name
- Work item types: **User Story**, **Bug**, **Task**, **Feature**, **Epic**
- Always set `System.AreaPath` to the resolved Area Path when creating work items. Otherwise items land at the project root and are invisible on the team's board
