# PR Reviews on GitHub

The review workflow, severity prefixes, and checklists are in the skill's `SKILL.md`. The sections below carry out its steps on GitHub with the `gh` CLI. No MCP server is needed.

Take `<owner>` and `<repo>` from `github.owner` and `github.repo` in the settings file that the provider check named. `<number>` is the pull request number. Replace each placeholder before running a command. The commands work in PowerShell and bash.

## Read the PR (Step 1)

1. Read the metadata, the conversation comments, and the earlier reviews:

   ```bash
   gh pr view <number> -R github.com/<owner>/<repo> --json number,url,title,body,author,state,isDraft,baseRefName,headRefName,headRefOid,changedFiles,closingIssuesReferences,comments,reviews
   ```

2. Read the changed files and the diff:

   ```bash
   gh api --hostname github.com --paginate "repos/<owner>/<repo>/pulls/<number>/files?per_page=100"
   gh pr diff <number> -R github.com/<owner>/<repo>
   ```

   A file with no `patch` (binary or too large) cannot take an inline comment.

3. Read the existing inline comments, so a finding is not repeated:

   ```bash
   gh api --hostname github.com --paginate "repos/<owner>/<repo>/pulls/<number>/comments?per_page=100"
   ```

4. Read the linked story, the issue listed in `closingIssuesReferences`. That list is empty when the PR does not target the default branch, so then take the number from `Resolves #<id>` in the description or `(#<id>)` in the commit messages.

   ```bash
   gh issue view <id> -R github.com/<owner>/<repo> --json number,title,body,comments
   ```

5. Compare `author.login` from step 1 with the active login, ignoring case. If they match, this is a self-review (see Step 5).

   ```bash
   gh api --hostname github.com user --jq .login
   ```

## Post Comments (Step 4)

Do not post findings one at a time. Collect them, and send them with the summary and the result as **one review** in Step 5.

Each inline comment is an object in the review's `comments` array:

| Field | Value |
|---|---|
| `path` | File path relative to the repository root, with `/` separators |
| `body` | One finding, starting with its severity prefix |
| `line` | Line number in the file, not a position in the diff |
| `side` | `RIGHT` for an added or unchanged line (new file numbering); `LEFT` for a deleted line (old file numbering) |
| `start_line`, `start_side` | Only for a range: its first line and side. `line` and `side` are then its last |

The line must be inside a diff hunk of that file. Put a finding about any other line, or about no particular file, in the review's `body` and name the file and line there. One invalid line makes GitHub reject the whole review. Do not use the `position` field.

## Send the Review (Step 5)

### Choose the result

| Shared result | `event` |
|---|---|
| No issues | `APPROVE` |
| Minor issues, not blocking | `APPROVE`, with the suggestions as comments |
| Needs an answer or a small fix | `REQUEST_CHANGES` |
| Critical | `REQUEST_CHANGES`, with the `[CRITICAL]` finding first in `body` and in `comments` |

**Self-review:** GitHub lets authors only comment on their own pull request. Use `COMMENT` whatever the result, state the result in `body`, and begin `body` with "This is a self-review comment, not an approval." Tell the user the same: the PR is not approved.

### Write the payload

With your file-writing tool, write the review as UTF-8 JSON to a new, uniquely named file in the system temporary folder, outside the repository. Do not build the JSON in the shell: quoting and encoding differ between PowerShell and bash.

```json
{
  "commit_id": "<headRefOid>",
  "event": "REQUEST_CHANGES",
  "body": "Summary of the review.\n\nFindings with no inline anchor go here.",
  "comments": [
    {
      "path": "src/app.py",
      "line": 42,
      "side": "RIGHT",
      "body": "**[BUG]** The empty list case raises `IndexError`."
    }
  ]
}
```

- Always set `event`. Without it GitHub saves a pending draft and submits nothing.
- Always set `body`. `REQUEST_CHANGES` and `COMMENT` require it.
- `commit_id` is the `headRefOid` that was reviewed. Use `[]` for `comments` when there are none.
- In JSON, `\n` is a line break.

### Send it once

Check that the head has not moved. If it has, read the new changes and update the payload first.

```bash
gh pr view <number> -R github.com/<owner>/<repo> --json headRefOid --jq .headRefOid
gh api --hostname github.com --method POST "repos/<owner>/<repo>/pulls/<number>/reviews" --input "<payload-file>"
```

Then delete the payload file. The response holds the review's `state` and `html_url`; report both.

## When the Send Fails

- **403:** stop. The active login or token cannot write the review. Say that it needs write permission on pull requests (fine-grained token: "Pull requests" repository permission, read and write; classic token: `repo`, or `public_repo` for a public repository), and pass on GitHub's message. Do not switch accounts, sign in again, change `GH_TOKEN` or `GITHUB_TOKEN`, or try another way to post. The user decides what to do.
- **422:** nothing was posted. Read the error. For a line that cannot be resolved, move that finding into `body` or correct its line. If GitHub says you cannot approve or request changes on your own pull request, apply the self-review rule. You may already have a pending review on the PR, which only the user should submit or delete.
- **Timeout or server error:** list the reviews (`gh api --hostname github.com --paginate "repos/<owner>/<repo>/pulls/<number>/reviews?per_page=100"`) before sending again, so the review is not posted twice.
