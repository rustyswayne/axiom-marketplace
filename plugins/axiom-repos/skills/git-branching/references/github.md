# Git Branching on GitHub

The branch rules are in the skill's `SKILL.md` and apply here too.

## Resolve Branch Pattern

1. Read the settings file that the provider check named.
2. Take `github.owner`, `github.repo`, and `github.branchPattern`. If `owner` or `repo` is missing, offer `axiom-repos:init-solution` and stop.
3. If `branchPattern` is not set, default to `{story-id}-{slug}`

`{story-id}` is the GitHub issue number, and `{slug}` comes from that issue's title.

For `{member-name}`, run `gh api --hostname github.com user --jq .login` and use the `shortName` of the `team.json` member whose `githubLogin` matches it, ignoring case. If none matches, ask. Do not guess.

## Issue Lookup

If the user gave no issue number, take it from the change's `ado`, or ask for it. Skip this lookup for a change whose note says it needs no issue. Read the issue before you name the branch:

```bash
gh issue view {story-id} --repo github.com/OWNER/REPO --json number,title,state,url
```

- The `url` must contain `/issues/`. A `/pull/` URL means the number is a pull request: say so and ask for the issue number.
- If `state` is `CLOSED`, say so and confirm before going on.
- If the command fails, report the error and stop. Do not switch to another login.

## Branch Lookup

Fill the resolved `branchPattern` with the issue number and a `*` for the slug, and list local and remote branches that match:

```bash
git fetch origin
git branch -a --list "{story-id}-*" "origin/{story-id}-*"
```

For a pattern with a prefix such as `user/{member-name}/{story-id}-{slug}`, put the same prefix in both globs (`"user/jane/{story-id}-*"` and `"origin/user/jane/{story-id}-*"`).
