# Story Writes on GitHub

The templates, draft, validation, and approval steps are in the skill's `SKILL.md`. The sections below carry out its routing and write steps on GitHub with the `gh` CLI. A work item is an issue. No MCP server or helper script is needed.

Take `<owner>` and `<repo>` from `github.owner` and `github.repo` in the settings file that the provider check named. If either is missing, offer `axiom-repos:init-solution` and stop. Replace each placeholder before running a command. The commands work in PowerShell and bash.

## Prerequisites

- **`gh`**, signed in to github.com. Check with `gh auth status --hostname github.com`
- **Write access to Issues.** A fine-grained token needs Issues: read and write

## Where Each Section Goes

| Draft | GitHub |
|---|---|
| Title | Issue title |
| Body | Issue body |
| Summary (a bug's) | First lines of the issue body, before the first heading |
| Acceptance criteria | A `## Acceptance Criteria` section, last in the body. No section when there are none |
| Tags | Labels |
| Assignee | The roster's `githubLogin` |
| Parent | The new issue is a sub-issue of the parent |
| `github.issue_type` | Issue type. None when the template has no type |

A solution override with no `github` block takes that block from the bundled template of the same type.

## Resolve Routing Metadata (Step 4)

1. **Assignee (optional):** find the person's `githubLogin` in `team.json` by short name or display name. If they have none, ask. Do not guess. Check the login can be assigned; a 404 means it cannot, so say so and ask whether to go on without it:

   ```bash
   gh api --hostname github.com repos/<owner>/<repo>/assignees/<login> --silent
   ```

2. **Labels:** list the labels, and match the tags to them, ignoring case:

   ```bash
   gh label list -R github.com/<owner>/<repo> --limit 1000 --json name
   ```

3. **Parent (optional):** it must be an issue number. Read it; a URL that contains `/pull/` is a pull request, so ask for the issue:

   ```bash
   gh issue view <parent> -R github.com/<owner>/<repo> --json number,title,state,url
   ```

In the draft (Step 6), show the issue type, labels, assignee, and parent with the title and body. Name each label that does not exist yet.

## Create the Issue (Step 7)

1. **Missing labels.** `gh` will not create them on its own. For each, ask: create it, or leave it off? Create only after the user agrees:

   ```bash
   gh label create "<label>" -R github.com/<owner>/<repo>
   ```

2. Write the title to one temporary file, with no line break at the end, and the body to another. Put both outside the repository. Delete them when the write is done.

3. Note the current UTC time, then create the issue. Leave out `type`, `labels[]`, or `assignees[]` when there is none, and repeat `labels[]` for each label:

   ```bash
   gh api --hostname github.com --method POST repos/<owner>/<repo>/issues -F title=@<title-file> -F body=@<body-file> -f type=<type> -f "labels[]=<label>" -f "assignees[]=<login>" --jq "{number, id, url: .html_url, type: .type.name, labels: [.labels[].name], assignees: [.assignees[].login]}"
   ```

4. **The type does not exist.** A 422 whose `errors` name the field `type` means nothing was created. Run the command again without `type`, and tell the user the issue has no type. Retry this way for that error only.

5. **No clear answer** (a timeout, a network error, or a 5xx). The issue may exist. A new issue can take a moment to show in lists, so wait, then look:

   ```bash
   gh api --hostname github.com "repos/<owner>/<repo>/issues?state=all&sort=created&per_page=30" --jq ".[] | select(.pull_request | not) | {number, id, title, author: .user.login, created_at, url: .html_url}"
   gh api --hostname github.com user --jq .login
   ```

   It is your issue only when the title matches the draft, the author is the signed-in login, and `created_at` is not before the time you noted. Then carry on with it. If no issue matches all three, or more than one does, tell the user what you found and ask before creating again.

6. **Compare the result with the draft.** GitHub drops a type, label, or assignee without an error when the account lacks the permission to set it. Name anything that is missing.

## After the Issue Exists

Keep the `number` and `id`. **Never create the issue again.** When a later step fails, report the issue's URL and the step that failed, and retry only that step.

**Link to a parent.** `sub_issue_id` is the new issue's `id`, not its number:

```bash
gh api --hostname github.com --method POST repos/<owner>/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<id> --jq .number
```

Before a retry, check whether the link is already there; a second link is refused. An issue has one parent.

```bash
gh api --hostname github.com --paginate repos/<owner>/<repo>/issues/<parent>/sub_issues --jq ".[].number"
```

**Parent and children together** (a PRD or an epic): create the parent first, read its `number`, then create and link each child.

**An epic from a design vault:** create it with the `epic` template, and put its issue number in the epic note's `ado`. A change's story created after that is linked to it as above, and so is a story that already exists. For that one, read its `id` first:

```bash
gh api --hostname github.com repos/<owner>/<repo>/issues/<number> --jq "{number, id, url: .html_url}"
```

A URL that contains `/pull/` is a pull request, so ask for the issue. Do not take the `id` from `gh issue view --json id`: that is a node ID, and the link call refuses it.

## Update an Existing Issue (Step 8)

Read the issue first:

```bash
gh issue view <number> -R github.com/<owner>/<repo> --json number,title,body,labels,assignees,url
```

If the URL contains `/pull/`, the number is a pull request. Stop and ask for the issue number; the commands below would change the pull request.

A new body replaces the whole body. Start from the current one, change only the sections that need it, and keep the rest.

Before any write, resolve a new assignee and match new labels as in Step 4. For each label that does not exist, ask as in Step 7, and create it only after the user agrees. A missing label makes `gh issue edit` fail after the body has already changed.

Show the change, including each label and assignee to add or remove, and get approval. Then send only what changes. Leave out each option that does not apply:

```bash
gh api --hostname github.com --method PATCH repos/<owner>/<repo>/issues/<number> -F title=@<title-file> -F body=@<body-file> -f type=<type> --jq .html_url
gh issue edit <number> -R github.com/<owner>/<repo> --add-label "<label>" --remove-label "<old-label>" --add-assignee <login> --remove-assignee <old-login>
```

- **Reassigning** replaces the assignee: add the new login and remove the old one. When the issue has more than one assignee, ask which to remove.
- **Labels:** remove one only when the user asks.
- **Type:** if the type does not exist, a 422 names the field `type` and the whole PATCH is refused. Send it again without `type`, and tell the user the type did not change.
- **A failed second command:** the title and body are already saved, and part of the command may have applied, such as a label removal. Say so, read the issue again, and retry only what is missing.

## Verify and Surface the Result (Step 9)

Read the issue back, check the title, body, type, labels, and assignee against the draft, and give the user its URL:

```bash
gh api --hostname github.com repos/<owner>/<repo>/issues/<number> --jq "{title, body, url: .html_url, type: .type.name, labels: [.labels[].name], assignees: [.assignees[].login]}"
```

## Errors

On a 403, or "Resource not accessible by personal access token", name the permission the token lacks and stop. Do not switch accounts, sign in again, or change `GH_TOKEN` or `GITHUB_TOKEN`.
