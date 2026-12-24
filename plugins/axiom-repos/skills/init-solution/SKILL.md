---
name: init-solution
description: "Set up a GitHub or Azure DevOps solution repo's .teamwork folder for the axiom-repos skills. Activates for init solution, set up teamwork, missing project.json, or scaffold .teamwork."
---

# Init Solution

Set up the current repository's `.teamwork/` files. Preview every proposed write and get approval before changing files.

## 1. Inspect the repository

1. Find the root with `git rev-parse --show-toplevel`. If this fails, explain that setup needs a Git repository and stop.
2. Read `.teamwork/project.json` when it exists. If it is invalid JSON or is not an object, ask the engineer to fix it before continuing.
3. Check for `.teamwork/team.json`, `.teamwork/hooks/check_version_bump.py`, and `.teamwork/databricks.json`. Existing files stay in place. Workflow and template overrides are maintained by the solution.

If the engineer only wants to link a vault, or `axiom-design:vault-init` supplies the vault name for linking, go directly to steps 4 and 7. Preview only the addition of `vault` to `project.json`, or a new file containing only that key. This path needs no provider choice, remote lookup, or provider credentials. When the file has no `provider` and no `organization`, say in the preview that the vault link works without one, but the branch, issue, and pull request skills stop until a provider is set. Offer to go through steps 2 and 3 now, and carry on with the link alone if the engineer declines.

## 2. Select the provider

1. Read `git remote get-url origin`. Match the actual host and path, including Git's `git@host:path` syntax. A `github.com` remote with an owner and repository suggests GitHub. The [Azure DevOps origin forms](references/ado.md#resolve-the-repository) suggest Azure DevOps.
2. Honor an existing `provider` of `github` or `ado`. If it is absent and a top-level `organization` is present, keep Azure DevOps. If the explicit value is invalid, report it and stop. When the remote suggests another provider, explain which saved provider will be used and continue. If there is no saved provider, ask the engineer to confirm the suggested provider or choose the other one before collecting settings. With no suggestion, ask which provider to use.
3. Open the reference for the selected provider and follow it to collect the settings and roster. [GitHub](references/github.md) uses `gh`. [Azure DevOps](references/ado.md) uses the `azure-devops` MCP server for project and roster details.

## 3. Prepare project settings

- For a missing `project.json`, use the selected provider's project shape.
- Preserve every existing field. An existing legacy Azure DevOps file works through `organization` and needs no provider backfill. For GitHub, if neither `provider` nor `organization` is present, add `"provider": "github"` and a `github` block if one is absent. Keep any existing GitHub block. If the saved GitHub provider has missing or incomplete settings, or if the saved repository conflicts with the repository you verified, ask the engineer to correct the settings before continuing.
- For Azure DevOps, use the [Azure DevOps reference](references/ado.md) to collect missing `organization` and `projects` keys. If neither `provider` nor `organization` was present, also add `"provider": "ado"`. Include those additions in the approval preview. Preserve every existing key, including the vault link and any overrides. If existing Azure DevOps fields are incomplete or inconsistent with the selected project, ask the engineer to correct them before writing.
- The optional `vault` key can be added if it is absent. Keep every other existing setting and leave existing rosters, hooks, and overrides untouched.

## 4. Name the design vault (optional)

`project.json` can say which design vault the solution uses, so the `axiom-design` skills can tell a teammate what to link and can refuse a path to another project's vault:

```json
"vault": { "name": "my-project" }
```

`name` is the `project` value in the vault's `_meta/vault.json`. It is not a path. A vault's path differs from one workstation to the next, so it is never written to `.teamwork/`: each person keeps it in their own `.claude/settings.local.json`, which `axiom-design:vault-init` sets up.

An optional `"setting": "SOME_VARIABLE"` beside `name` says which environment variable holds the path. Leave it out unless the engineer asks for it; the default is `DESIGN_DOCS_VAULT`.

1. If `project.json` already has a `vault` key, leave it and report it as skipped
2. Get the name. `axiom-design:vault-init` passes it when it runs this skill. Otherwise ask whether the solution has a design vault, and if it does, ask for its name. Never guess it from a folder name
3. If there is no vault yet, skip the key and say that `axiom-design:vault-init` creates one and comes back here
4. Add `vault` as a top-level key. For an existing file, include the addition in the before-and-after preview.
5. Never write a path, a `oneDrive` value, or a `path` value under `vault`

## 5. Add the version hook if missing

Copy [`assets/check_version_bump.py`](assets/check_version_bump.py) to `.teamwork/hooks/check_version_bump.py`. Its function returns `[]` and its docstring says what to implement, so the pre-PR gate reports "no version policy defined for this solution" until the solution fills it in. Tell the engineer what the docstring asks for, but do not implement a rule unless they ask.

## 6. Collect Databricks settings if needed

Skip this step when `.teamwork/databricks.json` already exists.

Ask whether the solution uses Databricks. If it does, collect `.teamwork/databricks.json` with the Setup Profile workflow of `axiom-databricks:databricks-query-policy` in **collect-only mode** and include the result in the preview.

Skip the file when any of these conditions applies. State the reason in the preview and say that the engineer can run Setup Profile later.

- `axiom-databricks` is not installed
- The official `databricks` plugin is not installed (its `databricks:databricks-core` skill is not available), or `databricks --version` fails, because Setup Profile needs the CLI and the profile and warehouse commands
- Setup Profile stops, for example because the engineer has no profile for the solution's workspace

## 7. Preview and write

1. List files as new, updated, or skipped. Show the full content of every new file and the before-and-after lines for every addition to `project.json`. In vault-only mode, stop if the file already has a vault link.
2. Ask the engineer to approve, edit, or cancel. After an edit, show the updated preview and ask again. Canceling leaves the files unchanged.
3. Recheck the files before writing. If any changed since the preview, refresh the preview and ask again. Write only the approved content.
4. Tell the engineer to review and commit the approved `.teamwork/` files in the solution repository.
