# GitHub setup

## Verify access

1. Use a saved GitHub owner and repository when available. Otherwise read them from a GitHub HTTPS, SSH URL, or `git@github.com:owner/repo.git` origin and remove a trailing `.git`. If there is no GitHub origin, ask for the `owner/repo` on `github.com`.
2. If `gh` is missing, ask the engineer to install the GitHub CLI and stop. With CLI debug and shell tracing disabled, run `gh api --hostname github.com user --jq .login` to verify the credential that will make the requests. On failure, ask the engineer to check their environment credential or run `gh auth login --hostname github.com`, then stop.
3. Report the verified login and the credential source. Check for a nonempty `GH_TOKEN` first, then `GITHUB_TOKEN`, otherwise report a saved login. Never request, display, or store the credential value.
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
