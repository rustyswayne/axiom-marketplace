# GitHub Operations

The `repo-project` skill loads this page after its provider check returns `github`. All operations use the `gh` CLI. No MCP server is needed.

## Connection Details

Read `github.owner` and `github.repo` from the settings file that the provider check named. If either is missing, offer `axiom-repos:init-solution` and stop. Replace `OWNER` and `REPO` below with those values, or with the repository the user names. `LOGIN` is a GitHub login: `@me` for the user, or another person's `githubLogin` from `team.json`.

## Issues

| Need | Command |
|---|---|
| My open issues | `gh issue list --repo github.com/OWNER/REPO --assignee "@me"` |
| Someone's open issues | `gh issue list --repo github.com/OWNER/REPO --assignee LOGIN` |
| One issue with its comments | `gh issue view NUMBER --repo github.com/OWNER/REPO --json number,title,state,url,body,assignees,labels,milestone,comments` |
| Search this repo's issues | `gh search issues "TEXT" --repo OWNER/REPO` |
| My open issues in all repos | `gh search issues --assignee "@me" --state open` |
| Add a comment | `gh issue comment NUMBER --repo github.com/OWNER/REPO --body-file FILE` |

`gh issue list` and `gh pr list` show 30 results, and `gh run list` shows 20, unless you pass `--limit`. Say so when a list may be cut off.

`gh search` has no host option. If `GH_HOST` names a host other than `github.com`, set it to `github.com` for each search command.

Adding a comment needs **Issues: write** on a fine-grained token.

## Pull Requests

| Need | Command |
|---|---|
| Open PRs | `gh pr list --repo github.com/OWNER/REPO` |
| PRs by state | `gh pr list --repo github.com/OWNER/REPO --state merged` (or `closed`, `all`) |
| My PRs | `gh pr list --repo github.com/OWNER/REPO --author "@me"` |
| PRs waiting for my review | `gh pr list --repo github.com/OWNER/REPO --search "review-requested:@me"` |
| My PRs in all repos | `gh search prs --author "@me" --state open` |
| PRs waiting for my review in all repos | `gh search prs --review-requested "@me" --state open` |
| One PR, its files, and linked issues | `gh pr view NUMBER --repo github.com/OWNER/REPO --json number,title,state,url,body,files,closingIssuesReferences,reviewDecision,comments` |
| A PR's checks | `gh pr checks NUMBER --repo github.com/OWNER/REPO` |

To create, edit, or merge a PR, use `axiom-repos:pull-requests`. To review or comment on one, use `axiom-repos:pr-reviews`.

## Workflow Runs

| Need | Command |
|---|---|
| Recent runs | `gh run list --repo github.com/OWNER/REPO` |
| Runs for a branch | `gh run list --repo github.com/OWNER/REPO --branch BRANCH` |
| One run and its jobs | `gh run view RUN_ID --repo github.com/OWNER/REPO` |
| Logs of failed steps | `gh run view RUN_ID --repo github.com/OWNER/REPO --log-failed` |

## Not Available on GitHub

Boards, board columns, backlogs, iterations and sprints, saved queries, and WIQL have no GitHub version in this plugin yet. Say that they are not available, and do not put an issue list in their place without saying what it is. To create an issue from a template, use `axiom-repos:story-author`.

## Writes and Errors

- Run a command that changes something, such as adding a comment, only when the user asked for it. Show the text first, write it to a temporary file outside the repository, and delete the file afterward
- On a 403, or "Resource not accessible by personal access token", name the permission the token lacks and stop. Do not switch accounts, sign in again, or change `GH_TOKEN` or `GITHUB_TOKEN`
