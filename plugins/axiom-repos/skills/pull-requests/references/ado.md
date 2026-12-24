# Pull Requests on Azure DevOps

The lifecycle steps and shared rules are in the skill's `SKILL.md`. The sections below carry out its steps on Azure DevOps. For **A change with no issue** (step 2 of the skill), leave out each part marked "with a story".

## Prerequisites

- Read `.teamwork/project.json` to resolve `{repoGuid}`, `{project}`, the project GUID, and the target branch.
- Read `.teamwork/team.json` when assigning reviewers, to resolve `adoId` from short names
- The tools are on the `azure-devops` MCP server (`mcp__azure-devops__{tool}`). The full table is in `axiom-repos:repo-project`

## Create Pull Request (Step 3)

Call `repo_pull_request_write` with `action: "create"` and:

- `repositoryId`: `{repoGuid}` from `project.json`
- `sourceRefName`: `refs/heads/{branch-name}`
- `targetRefName`: `refs/heads/main`, unless the user names another branch
- `title`: `[#{story-id}] {descriptive title}` with a story, and `{descriptive title}` without one
- `description`: as step 3 of the skill says, and with a story, the work item written as `Resolves #{story-id}`: when the PR completes, ADO moves the story to `Resolved`, and a person moves it to `Closed`. The limit is 4,000 characters. For a change, when the Delta would pass 4,000 characters, leave it out and post it as the PR's first comment thread
- `workItems`, with a story: the story ID, as a space-separated string if more than one
- `isDraft`: `true` for work in progress, with `[WIP]` at the start of the title
- **Work-item transition on, with a story.** Only `az repos pr create` turns it on at create: pass `--transition-work-items true`, and check that `completionOptions.transitionWorkItems` is `true` in its output. The MCP `create` action has no such field, and a separate update may not keep completion options without autocomplete, so on the MCP path the PR starts with it off. Either way, setting autocomplete rewrites the completion options: the merge step below sets `transitionWorkItems: true` again, and a person completing in the web page keeps "Complete associated work items" ticked. Say so to the user when the PR opens

## Link Work Item (Step 4, with a story)

- Pass `workItems` at create time. ADO creates the link itself
- **Verify the link:** call `repo_pull_request` `get` with `includeWorkItemRefs: true` and check that the work item is listed. A PR made through `az repos pr create` silently ignores `--work-items`, so check there too
- Only if the link is missing, call `wit_work_item_link_write` with `action: "link_to_pull_request"`, `workItemId`, `pullRequestId`, `repositoryId`, and `projectId`. Calling it when the link already exists returns `Relation already exists`; skip it then

## Assign Reviewers (Step 5)

1. Once the user confirms the reviewer, look up the chosen reviewer's `adoId` in `.teamwork/team.json`
2. Call `repo_pull_request_write` with `action: "update_reviewers"`, `reviewerAction: "add"`, and `reviewerIds`
3. For a change's note owners, never guess an `adoId`

## Merge (Step 6)

Call `repo_pull_request_write` with `action: "update"`, `autoComplete: true`, `mergeStrategy: "NoFastForward"`, `deleteSourceBranch: true`, and, with a story, `transitionWorkItems: true`. The PR completes as soon as its branch policies pass. With a story, do not close the story: the `Resolves` line moves it to `Resolved`, and a person closes it.

## Vote Values

The vote values are in `axiom-repos:repo-project`.
