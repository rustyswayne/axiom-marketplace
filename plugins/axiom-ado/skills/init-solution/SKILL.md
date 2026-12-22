---
name: init-solution
description: "Set up a solution repo's .teamwork folder for the axiom-ado skills: project.json and team.json filled from the git remote and Azure DevOps, plus a version-check hook stub. Use when: a axiom-ado skill reports a missing .teamwork file, starting in a repo that has no .teamwork, or adding the version hook to an existing one. Activates for init solution, set up teamwork, missing project.json, scaffold .teamwork."
---

# Init Solution Skill

Scaffold the `.teamwork/` files that the `axiom-ado` skills read, in the current repo. The files hold this solution's Azure DevOps settings, so nothing is hard-coded in the marketplace.

## What it writes

| File | Read by | Written |
|---|---|---|
| `.teamwork/project.json` | `axiom-ado:ado-project`, `axiom-ado:git-branching`, `axiom-ado:pull-requests`, `axiom-ado:pr-reviews`, `axiom-ado:story-author` and its `wit_write.py` | Always, if missing |
| `.teamwork/team.json` | `axiom-ado:ado-project`, `axiom-ado:git-branching` (the current user's `shortName`), `axiom-ado:pull-requests` (reviewers) | Always, if missing |
| `.teamwork/hooks/check_version_bump.py` | the `axiom-ado:pull-requests` pre-PR gate | Always, if missing (a stub that does nothing until implemented) |
| `.teamwork/databricks.json` | `axiom-databricks:databricks-query-policy` | Only if the engineer says the solution uses Databricks |

`project.json` can also say which design vault the solution uses, as a `vault` key (step 4). It holds the vault's name, never its path: the path differs per workstation and stays in each person's `.claude/settings.local.json`.

Overrides are **documented, not scaffolded**. A solution adds `.teamwork/templates/{type}.md`, or `.teamwork/workflows/git/branch-strategy.md`, `create-pr.md`, or `review-pr.md`, only when its rules differ from the skill defaults.

## When to Use This Skill

- A `axiom-ado` skill said a `.teamwork` file is missing and offered to run this skill
- The engineer is starting in a repo that has no `.teamwork/`
- The engineer wants the version hook added to a repo that already has `project.json`

## Rules

- **Review before commit.** Show every file you would write and its content. Write nothing until the engineer approves. The engineer commits `.teamwork/` in the solution repo.
- **Safe to run again.** Add missing files only. Never overwrite or edit an existing file. Report each existing file as skipped. The one exception is the `vault` key: it may be added to an existing `project.json` that has none (step 4), shown as a change and approved like a new file.
- **Never invent values.** A GUID, board field, or person that you cannot read from git or ADO is asked for, not guessed.
- **`team.json` holds names and email addresses.** It is written only into a repo's own `.teamwork/` folder, never into a plugin.

## Workflow

### 1. Find what is already there

1. Find the repo root (`git rev-parse --show-toplevel`). If this is not a git repo, say so and stop
2. List which of the four files above already exist under `.teamwork/`. Those are skipped; everything below applies only to the missing ones

### 2. Read the git remote

Parse `git remote get-url origin` into organization, project, and repository. These forms are valid (the project may be URL-encoded, so decode it):

- `https://{org}@dev.azure.com/{org}/{project}/_git/{repo}`
- `https://dev.azure.com/{org}/{project}/_git/{repo}`
- `git@ssh.dev.azure.com:v3/{org}/{project}/{repo}`

If the remote is not Azure DevOps, or there is no `origin`, ask the engineer for the three values.

### 3. Fill `project.json` (if missing)

The shape is in [`assets/project.json`](assets/project.json). Use the `azure-devops` MCP server (`mcp__azure-devops__{tool}`) for the rest:

1. **Project GUID:** `core_list_projects` with `projectNameFilter` set to the project name; take the entry whose name matches exactly
2. **Repository GUID:** `repo_repository` `get` with `project` and `repositoryNameOrId`
3. **Team:** `core_list_project_teams` with `mine: true`. If the engineer is on more than one team, ask which. If on none, ask for the team name
4. **Area path:** `work` `get_team_settings` with `project` and `team` returns the team's default area path. Store it as `areaPath`. It is often nested or named differently from `{project}\{team}`, and work items created outside it do not show on the team's board. If the call does not return one, ask the engineer for it. Never build it from the project and team names
5. **Board:** the team's board has the team's name unless the engineer says otherwise
6. **Board column field and in-progress column:** the Kanban column field is a per-board reference name that looks like `WEF_{guid}_Kanban.Column`. Read one work item that is on the board with `wit_work_item` `get` and `expand: "Fields"`, and find the field name that ends in `_Kanban.Column`. If there is not exactly one such field, or no work item to read, ask for it. Ask for the name of the column that means "in progress", and offer `In Progress` as the default
7. Set `default: true` on the project, repository, and board, and `branchPattern` to `{story-id}-{slug}`

### 4. Name the design vault (optional)

`project.json` can say which design vault the solution uses, so the `axiom-design` skills can tell a teammate what to link and can refuse a path to another project's vault:

```json
"vault": { "name": "my-project" }
```

`name` is the `project` value in the vault's `_meta/vault.json`. It is not a path. A vault's path differs from one workstation to the next, so it is never written to `.teamwork/`: each person keeps it in their own `.claude/settings.local.json`, which `axiom-design:vault-init` sets up.

An optional `"setting": "SOME_VARIABLE"` beside `name` says which environment variable holds the path. Leave it out unless the engineer asks for it; the default is `DESIGN_DOCS_VAULT`.

1. If `project.json` already has a `vault` key, leave it and report it as skipped
2. Get the name. `axiom-design:vault-init` passes it when it runs this skill. Otherwise ask whether the solution has a design vault, and if it does, ask for its name. Never guess it from a folder name
3. If there is no vault yet, skip the key and say that `axiom-design:vault-init` creates one and comes back here
4. For a new `project.json`, add `vault` as a top-level key beside `organization`. For an existing one, add only this key: show the file's lines before and after, and change nothing else in it
5. Never write a path, a `oneDrive` value, or a `path` value under `vault`

### 5. Fill `team.json` (if missing)

[`assets/team.json`](assets/team.json) is the empty file (`{"members": []}`), and [`assets/team-member.json`](assets/team-member.json) is the template for one entry in `members`. The server has no tool that lists a team's members, so ask the engineer which people to add, by name or email. For each person, fill a copy of the member template:

1. Call `core_get_identity_ids` with the name or email. Use the identity it returns for `adoId`, `displayName`, and `email`. If it returns more than one match, ask which
2. `shortName` defaults to the lowercase first name. Show it and let the engineer change it. It must be unique in the file
3. `role` is asked per person, because ADO does not hold it. The `axiom-ado:pull-requests` skill prefers the role `Principal Engineer` when it recommends a reviewer

Put each filled entry in `members`. Never write the template's placeholder text into the repo: every field of every entry must hold a real value.

If the engineer would rather start with no members, write [`assets/team.json`](assets/team.json) as it is. Skills that need a person will then ask for them.

### 6. Add the version hook (if missing)

Copy [`assets/check_version_bump.py`](assets/check_version_bump.py) to `.teamwork/hooks/check_version_bump.py`. Its function returns `[]` and its docstring says what to implement, so the pre-PR gate reports "no version policy defined for this solution" until the solution fills it in. Tell the engineer what the docstring asks for, but do not implement a rule unless they ask.

### 7. Databricks (optional)

Ask whether the solution uses Databricks. If it does, collect `.teamwork/databricks.json` with the Setup Profile workflow of `axiom-databricks:databricks-query-policy`, so the format is defined in one place. Run it in **collect-only mode**: it checks the values and returns the file content, and writes nothing. Put the file in step 8's list like the others (`new`, or `exists, skipped`) and write it there, after approval.

Skip the file, with a one-line note in step 8's list saying why and that Setup Profile can be run later, when any of these is true. The rest of this skill carries on:

- `axiom-databricks` is not installed
- The official `databricks` plugin is not installed (its `databricks:databricks-core` skill is not available), or `databricks --version` fails, because Setup Profile needs the CLI and the profile and warehouse commands
- Setup Profile stops, for example because the engineer has no profile for the solution's workspace

### 8. Show, approve, write

1. Show a list: each file with `new` or `exists, skipped`, and the full content of each new file. A `vault` key added to an existing `project.json` is listed as `vault key added`, with the lines before and after
2. Ask the engineer to **Approve**, **Edit**, or **Cancel**. Write nothing before approval
3. Create `.teamwork/` and `.teamwork/hooks/` as needed and write the approved files
4. Tell the engineer to review the files and commit `.teamwork/` in this repo. Do not commit for them

## Missing configuration, from other skills

A skill that needs a `.teamwork` file that does not exist says which file is missing and offers this skill. It does not fail on a missing path and does not ask for the values each time.
