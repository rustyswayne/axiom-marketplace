# GitHub setup

## Verify access

1. Resolve the owner and repository from `origin`. Accept GitHub HTTPS, SSH URL, and `git@github.com:owner/repo.git` forms. Remove a trailing `.git` and use the owner and repo on the `github.com` host. For a missing or unknown origin, use the saved GitHub settings or ask for the `owner/repo` on `github.com`.
2. If `gh` is missing, ask the engineer to install the GitHub CLI and stop. Otherwise run `gh auth status --hostname github.com`. Keep auth output out of the conversation and logs, run with CLI debug and shell tracing disabled, and use the command's exit status. On failure, ask the engineer to check their environment credential or run `gh auth login --hostname github.com`, then stop.
3. Run `gh api --hostname github.com user --jq .login` to verify the effective login. Report the login and the credential source. Check for a nonempty `GH_TOKEN` first, then `GITHUB_TOKEN`, otherwise report a saved login. Never request, display, or store the credential value. Stop if the login cannot be verified.
4. Run `gh repo view github.com/OWNER/REPO --json nameWithOwner,visibility`, substituting the resolved owner and repo. Verify that the response supplies a repository and its visibility. On failure, ask the engineer to verify the repository and the account's access, then stop. Use the returned canonical owner and repository names in the preview.
5. Explain that issue and pull request writes require write access. These read checks verify access for setup. If a later write returns a 403, check the token's repository access and issue or pull request write permissions.

## Prepare project settings

Use this shape for a new GitHub project file. For an existing file, follow the shared rules for adding missing settings and preserving overrides.

```json
{
  "provider": "github",
  "github": {
    "owner": "<verified repository owner>",
    "repo": "<verified repository name>",
    "branchPattern": "{story-id}-{slug}"
  }
}
```

`{story-id}` is the GitHub issue number. The repository's default branch is read from GitHub by the workflow that uses it.

## Prepare a missing roster

Offer the [empty roster](../assets/team.json) or ask which GitHub accounts to include. Verify each supplied login with GitHub and ask the engineer to resolve uncertain matches. Use the [member template](../assets/team-member.json), omit `adoId`, and set `githubLogin` to the verified login. Ask for any missing display name or role. Suggest a unique `shortName` and show it in the preview.

For a public repository, omit `email` from every proposed entry. Tell the engineer that the roster will be public and ask for explicit approval before writing any names. If they decline the names, offer an empty roster in a new preview. In a private repository, include email only when supplied for the roster. Preserve any existing roster file.
