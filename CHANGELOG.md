# Changelog

Each plugin is versioned on its own (`plugins/{plugin}/.claude-plugin/plugin.json`). Newest entries first.

## axiom-repos

### 2.3.0 — 2027-01-01

- `pull-requests` has steps for a review of your own pull request: each finding to fix gets its task note first, and then the fix. Before each push it lists the commits that no task note names.
- `git-branching` offers once per clone to add a git hook that checks a change's task notes after each commit. A no is remembered. A clone with hooks of its own is left alone.
- Both use `commit-check` of `axiom-design` 2.5.0, so update that plugin too.

### 2.2.0 — 2026-12-24

- `git-branching` and `pull-requests` stop when a design vault's change is built in another repo, and name the right one. They ask the vault's own copy of `vault.py`, so run `axiom-design:vault-update` on the vault after the plugins are updated. A vault with one project works as before.

### 2.1.1 — 2026-12-24

- The pull request evals name commits that exist in their test repo, and three checks state each condition on its own. No skill changed.

### 2.1.0 — 2026-12-24

- `git-branching` makes no branch for a design vault's change until the change has its story or issue, or a person has said that it needs none. For a change that needs none, `pull-requests` finds it by its branch name, drafts its close, and skips the work-item fields, the link, and the issue checks through the merge. `pr-reviews` then reads the change's own acceptance.
- `init-solution`, when it only links a vault, says that the other skills stop until the repo has a provider, and offers to set one. **A repo set up with only a vault link needs `/axiom-repos:init-solution` once.**

### 2.0.0 — 2026-12-24

- `axiom-ado` is now `axiom-repos`, and `ado-project` is now `repo-project`. Commands change from `/axiom-ado:` to `/axiom-repos:`, and the old names stop working. Solution settings, templates, and overrides stay as they are.
- To move an install, see "Moving from axiom-ado" in `README.md`.

### 1.8.0 — 2026-12-24

- `story-author` now works in GitHub repositories, creating and updating issues with the same six templates. Azure DevOps behavior is unchanged.
- Each template keeps its ADO fields in an `ado` block and its GitHub issue type in a `github` block. A solution override in the older flat format still works.

### 1.7.0 — 2026-12-23

- `git-branching`, `pull-requests`, `pr-reviews`, and `ado-project` now work in GitHub repositories, using the `gh` CLI. Azure DevOps behavior is unchanged.
- On GitHub, a story is an issue. Merging always waits for passing checks and your approval, and boards, backlogs, and iterations are not available.
- `story-author` still works with Azure DevOps only, and says so in a GitHub repository.

### 1.6.1 — 2026-12-23

- The Azure DevOps operations of `git-branching`, `pull-requests`, `pr-reviews`, `ado-project`, and `story-author` moved into a `references/ado.md` in each skill, read after the provider check. Commands and project settings are unchanged.

### 1.6.0 — 2026-12-22

- `init-solution` sets up GitHub and Azure DevOps repositories and previews changes before writing them.
- Workflow skills check the configured provider before contacting a repository service. Existing Azure DevOps settings still work through `organization`.
- Setup keeps a saved provider when the remote host differs. Vault linking works without provider sign-in, and workflows find shared settings in parent directories.

### 1.5.1 — 2026-12-22

- `story-author` calls its script as `<skill-dir>/scripts/...`, which the agent replaces with the skill's folder. It no longer relies on a variable only Claude Code fills in, and the command cannot run a solution repo's script by mistake.

### 1.5.0 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-comms

### 1.1.2 — 2026-12-22

- The `comms` skill lists its files by relative path. The session hook is unchanged.

### 1.1.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-databricks

### 1.0.2 — 2026-12-24

- `databricks-query-policy` names `axiom-repos`, the new name of `axiom-ado`.

### 1.0.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-design

### 2.5.0 — 2027-01-01

- **Task notes are checked at each commit.** `vault.py commit-check` says which task a commit leaves to update, or that no task is `doing`. With a change's name and `--base origin/main` it lists each commit of the branch that no task names.
- `commit-check --hook install` adds it to a clone as a git `post-commit` hook. Git runs it, so it works in Claude Code, Codex, Copilot CLI, and Antigravity CLI, and it never blocks a commit. `--hook remove` takes it out.
- The hook runs a copy of the script in the clone's `.git` folder, so a branch cannot change what runs. When the vault moves or its script changes later, `--hook status` says `outdated`, and `--hook install` repairs it.
- `change` says to set a task `doing` before its first edit, and to write a review finding's note before the fix.
- **Run `axiom-design:vault-update` on each vault.** The hook is added from the vault's own copy of `vault.py`. The vault schema stays at 2.14.0, and no note has to change.

### 2.4.0 — 2026-12-24

- **New skill `note-review`.** It answers the `%% ... %%` comments in any note, records each answer in the design's log or the note's History section, and marks it until a person has checked it. It writes nothing when someone saved the note during the pass.
- **Accepting a note has checks for every type.** Any note needs a summary, no open comment, and no answer still to check. A note whose type has an owner needs one too. A requirement, principle, term, risk, research note, runbook, and charter get checks of their own. A person may overrule a new check by giving a reason.
- `vault.py comments <note>` lists the open comments, the answers to check, and where to record an answer. `vault.py gate <note> --to <status>` lists the checks. Both write nothing, and take `--json` for a tool.
- Lint, `comments`, and `gate` read code as Markdown does. A comment between two stray backtick marks is found, and an example in a `~~~` or four-backtick fence is not a comment.
- The rules for comments and for status moved from `design-docs` to `note-review`. In a legacy vault, `design-docs` still does both.
- The vault schema stays at 2.14.0, and no note has to change. Run `axiom-design:vault-update` to bring the new `vault.py` into a vault.

### 2.3.0 — 2026-12-24

- **Add a project to a vault.** `vault-init` offers it when it finds a vault, and asks the charter questions for that project only. Underneath, `vault.py add-project` and `add-repo` write the project list in `_meta/vault.json` and change no note. They refuse while a change names no repo that `migrate` can still fill in, and never store a sign-in from an address.
- `vault.py repo` says which repo and project the working folder is, from its git `origin`, and stops when a change is built in another repo. It reads an SSH host alias from the person's own SSH settings. `change` uses it to fill in a change's `repo`.
- `work`, `tasks`, and `close --pending` show the repo of each change in a vault with more than one repo. `work` and `index` take `--project` to show one project.
- The vault schema stays at 2.14.0, and no note has to change. Run `axiom-design:vault-update` to bring the new `vault.py` into a vault.

### 2.2.2 — 2026-12-24

- One check in the eval for a change with no issue now states each condition on its own, so good replies stop failing it. No skill changed.

### 2.2.1 — 2026-12-24

- `change` needs a change's story or issue before its branch is made. It drafts one for approval when the change becomes `ready`, and stops at the start of the work when `ado` is still empty. A person can say that one change needs none, and the change records it.

### 2.2.0 — 2026-12-24

**Update the plugin before the vault.** Everyone who shares a vault needs this version first. An older plugin reads the new `ANSWERED` marker as a new comment. Then run `vault-update`, with its migrate step, once per vault. A vault with one project needs no other edit.

- One vault can hold several projects. `_meta/vault.json` takes an optional `projects` list, and each project has its own charter, repos, and `allowSelfApproval`. Without the list, a vault works as before. Schema 2.14.0.
- A change names its `repo`, and `pr` holds the full address. Lint checks both against the settings. `migrate` writes the repo on every change while the vault has only one, finished changes too.
- A requirement, principle, design, or decision may name the `projects` it covers.
- Self-approval comes from the project that owns the change's repo. One project's opt-in never reaches another.
- A task may say which model built it, in `built_with`. The `change` skill writes it with the commit.
- Lint counts answers to check (`%% ANSWERED: H01 %%`) apart from open comments. Words under a `## History` heading do not count toward a note's limit.
- The `work` board has a **By repo** tab.

### 2.1.2 — 2026-12-24

- Skills name `axiom-repos`, the new name of `axiom-ado`.

### 2.1.1 — 2026-12-24

- `change` now offers `axiom-ado:story-author` in GitHub repositories too. A change whose work already has an issue still uses its number.

### 2.1.0 — 2026-12-23

- A project can opt into explicit author self-approval with the vault's `allowSelfApproval` setting, which defaults to `false`.
- Vault lint compares wiki links such as `[[stakeholders#Alex Kim]]` with plain names in `owner` and `approved_by`. Existing vaults may see new self-approval warnings after updating.

### 2.0.1 — 2026-12-23

- `vault-close` reads the merge and approvals from GitHub in a GitHub repository, not only from Azure DevOps.
- In a GitHub repository, `change` records the issue number on the change, so its close can be drafted with the pull request.

### 2.0.0 — 2026-12-23

- **Removed:** the `design-plan` skill, its checker, and the plan template. Plan work with `axiom-design:change`, and group changes toward one goal under an epic.
- Vault schema 2.13.0: a design has no implementation plan. The term `task (change)` replaces `task (plan)`, and `feature (plan)` is gone.
- To move a vault, run `axiom-design:vault-update`. It lists `plan.md`, `feature (plan).md`, and `task (plan).md` as stale; delete them once no note links to them. An old `.plan` part still passes lint. Write its unbuilt work as changes, then set it `superseded`.
- `vault-upgrade` still copies a legacy plan section as written, so no text is lost.

### 1.13.2 — 2026-12-22

- Skills call the shared `scripts/` and `assets/` as `<skill-dir>/../../...`, which the agent replaces with the skill's folder. They no longer rely on a variable only Claude Code fills in, and a command cannot resolve against the working folder.

### 1.13.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-engineering

### 1.0.1 — 2026-12-22

- First release in the `axiom` marketplace.
