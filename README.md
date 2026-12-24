# axiom marketplace

## What this is

The Axiom team's Claude Code plugins. Install a plugin once and its skills work in **every** project on your machine, with nothing copied into each repo. Updates arrive on their own: there is no `git pull` and nothing to merge.

Claude Code keeps the installed copy in `~/.claude/plugins/`. **Don't edit it**, because every update replaces it. To change a skill, see [CONTRIBUTING.md](CONTRIBUTING.md).

| Plugin | Skills | For |
|---|---|---|
| `axiom-design` | `design-docs`, `note-review`, `ux-flow`, `ux-flow-trace-check`, `vault-init`, `vault-update`, `vault-lint`, `vault-impact`, `vault-brief`, `vault-inbox`, `lexicon`, `vault-upgrade`, `capability`, `change`, `vault-close` | Design docs and ADRs, the staged UX flow, and changes with their tasks in a design vault (Obsidian), plus setting up, refreshing, checking, querying, and briefing from a schema v2 vault, and keeping its vocabulary consistent |
| `axiom-engineering` | `code-review`, `git-workflow`, `python-quality` | Code review, git branching and commits, and Python quality standards, in any repo |
| `axiom-repos` | `repo-project`, `git-branching`, `pull-requests`, `pr-reviews`, `story-author`, `init-solution` | PRs, reviews, branching, and lookups for GitHub and Azure DevOps, work-item authoring on both, plus Azure DevOps boards, in any repo that has a `.teamwork/` folder |
| `axiom-databricks` | `databricks-query-policy` | A solution's own Databricks query rules: its profile and warehouse, query policies, and sensitive results. Everything else Databricks comes from the official `databricks` plugin |
| `axiom-comms` | `comms` | The team's communication rules (answer first, short lines, ranked choices, sharp questions) added to every session by a hook, and a skill for rewriting long text to them |

## Prerequisites

Each prerequisite comes with a command that shows it works.

| Need | Windows | macOS | Check |
|---|---|---|---|
| Claude Code | already installed | already installed | `claude --version` |
| git | Git for Windows | `brew install git` | `git ls-remote https://github.com/rustyswayne/axiom-marketplace` |
| `uv` (runs the installer and the skills' Python scripts) | `winget install astral-sh.uv` | `brew install uv` | `uv --version` |
| The [GitHub CLI](https://cli.github.com/), signed in (for `axiom-repos` in a GitHub repo) | `winget install GitHub.cli`, then `gh auth login` | `brew install gh`, then `gh auth login` | `gh auth status --hostname github.com` |
| The `azure-devops` MCP server, signed in (for `axiom-repos` in an Azure DevOps repo) | configured in your Claude Code settings | configured in your Claude Code settings | `/mcp` lists `azure-devops` as connected |
| An Azure DevOps credential (for `axiom-repos:story-author` in an Azure DevOps repo only): an `az` login, or else an `ADO_PAT` with work-item write scope | `winget install Microsoft.AzureCLI`, then `az login`; or the PAT in your environment or a git-ignored `.env` at or above the repo root | `brew install azure-cli`, then `az login`; or the PAT, the same | `az account show`, or the helper command under Verify prints usage |
| The official `databricks` plugin (for `axiom-databricks`, and for all other Databricks work) | the installer offers it | the installer offers it | `/plugin` lists `databricks` under **Installed** |
| A design vault (for `axiom-design`) | the team's shared library, synced | the team's shared library, synced | the folder has `_meta/vault.json` (schema v2) or `Designs/` (legacy). No vault yet, or not linked? See "Set up a design vault" |

Claude Code fetches the marketplace without prompting for credentials, so `git ls-remote` must work **before** you install. If it asks for a password or fails, fix git credentials first.

## Install

Two commands, the same in PowerShell, zsh, and bash:

```bash
claude plugin marketplace add https://github.com/rustyswayne/axiom-marketplace
uv run "$HOME/.claude/plugins/marketplaces/axiom/scripts/install.py"
```

If you keep Claude Code's settings somewhere other than `~/.claude` (the `CLAUDE_CONFIG_DIR` setting), use that folder in place of `$HOME/.claude`.

The installer is safe to run again. It:

1. Backs up `settings.json` (as `settings.json.bak-{date}`) and merges in the `axiom` marketplace with `autoUpdate` on and each plugin turned on. It keeps every key you already have, and leaves alone a plugin you set to `false` or an `autoUpdate` you set to `false`
2. Leaves `DESIGN_DOCS_VAULT` as it is, and never asks for a vault. Each repo sets its own vault path in `.claude/settings.local.json` (see "Set up a design vault"). Pass `--vault "<folder>"` to set a default for repos that set none
3. Installs the five plugins at user scope, and offers the official `databricks` plugin that `axiom-databricks` builds on
4. Finds copies of the UX skills left by `ux-flow-skills/build.sh --install` (`ux-flow` and `ux-flow-trace-check` in the `skills` folder of your Claude Code settings folder, normally `~/.claude/skills`) and asks before removing each one, because they would load beside the plugin's version. It looks nowhere else
5. Prints what changed and how to undo it

It never writes a secret, and it changes nothing in any project repo. Options: `--vault "<folder>"` to set a default vault, `--dry-run` to show what it would do and change nothing, and `--yes` to take the defaults without prompting (it never deletes a folder).

When it finishes, start a new Claude Code session, or run `/reload-plugins`.

### Install by hand

If you would rather not run the script, run `claude plugin marketplace add` as above, then install the plugins you want:

```bash
claude plugin install axiom-design@axiom --scope user
claude plugin install axiom-engineering@axiom --scope user
claude plugin install axiom-repos@axiom --scope user
claude plugin install axiom-databricks@axiom --scope user
claude plugin install axiom-comms@axiom --scope user
claude plugin install databricks@claude-plugins-official --scope user
```

Then open `~/.claude/settings.json` (on Windows, `%USERPROFILE%\.claude\settings.json`) and turn on auto-update, keeping everything else as it is:

**Turn on auto-update.** Add `"autoUpdate": true` to the `axiom` entry that `marketplace add` wrote. Updates are off by default for team marketplaces. You can do the same in Claude Code with `/plugin` → **Marketplaces** → **axiom** → **Enable auto-update**.

The result looks like this (other keys you already have are left out):

```json
{
  "extraKnownMarketplaces": {
    "axiom": {
      "source": { "source": "git", "url": "https://github.com/rustyswayne/axiom-marketplace" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "axiom-design@axiom": true,
    "axiom-engineering@axiom": true,
    "axiom-repos@axiom": true,
    "axiom-databricks@axiom": true,
    "axiom-comms@axiom": true
  }
}
```

If you used `ux-flow-skills/build.sh --install` before, delete the old copies, or each UX skill shows up twice:

```bash
# macOS
rm -rf ~/.claude/skills/ux-flow ~/.claude/skills/ux-flow-trace-check
```

```powershell
# Windows
Remove-Item -Recurse -Force "$HOME\.claude\skills\ux-flow", "$HOME\.claude\skills\ux-flow-trace-check"
```

## Moving from axiom-ado

`axiom-repos` 2.0.0 is the new name of `axiom-ado`, and `repo-project` is the new name of `ado-project`. The old commands, such as `/axiom-ado:story-author`, stop working. Solution settings, templates, and overrides stay as they are. Edit any note or instruction of your own that names `axiom-ado:`.

| Tool | Steps |
|---|---|
| Claude Code | `claude plugin marketplace update axiom`. The marketplace's rename map moves the install. If `claude plugin list` does not show `axiom-repos` enabled, run `claude plugin install axiom-repos@axiom --scope user` |
| Codex | `codex plugin marketplace upgrade axiom`, then `codex plugin add axiom-repos@axiom` and `codex plugin remove axiom-ado@axiom` |
| Copilot CLI | `copilot plugin marketplace update axiom`, then `copilot plugin install axiom-repos@axiom`. If `axiom-ado` still shows, run `copilot plugin uninstall axiom-ado@axiom` |
| Antigravity CLI | Update your checkout, then `agy plugin install ./plugins/axiom-repos` and `agy plugin uninstall axiom-ado` |

`axiom-design` and `axiom-databricks` name the new commands from 2.1.2 and 1.0.2. If you have either installed, update it too, then start a new session. An older copy still points to `/axiom-ado:`.

| Tool | For each of the two that you have installed |
|---|---|
| Claude Code | `claude plugin update axiom-design@axiom` |
| Codex | `codex plugin add axiom-design@axiom` |
| Copilot CLI | `copilot plugin update axiom-design@axiom` |
| Antigravity CLI | `agy plugin install ./plugins/axiom-design` |

Use `axiom-databricks` in place of `axiom-design` for the other one.

If managed settings name `axiom-ado@axiom`, an admin changes them to `axiom-repos@axiom`.

## Verify

Start a new Claude Code session in any folder, then:

1. Run `/plugin`. Under **Installed**, each plugin you installed from `axiom` shows version `1.0.0` or later.
2. Type `/axiom-design:` and check that `design-docs`, `note-review`, `ux-flow`, `ux-flow-trace-check`, `vault-init`, `vault-update`, `vault-lint`, `vault-impact`, `vault-brief`, `vault-inbox`, `lexicon`, `vault-upgrade`, `capability`, `change`, and `vault-close` are listed. Type `/axiom-engineering:` and check that `code-review`, `git-workflow`, and `python-quality` are listed. Type `/axiom-repos:` and check that `repo-project`, `git-branching`, `pull-requests`, `pr-reviews`, `story-author`, and `init-solution` are listed. Type `/axiom-databricks:` and check that `databricks-query-policy` is listed. Type `/axiom-comms:` and check that `comms` is listed.
3. If you installed `axiom-design`, ask Claude to run the formatting check on any note in your vault. It runs `uv run ".../axiom-design/.../scripts/check_md_format.py"` and prints `[OK] Formatting OK.` or a list of findings.
4. If you will use `story-author`, run its helper. It should print usage, not an error:

```bash
uv run "$HOME/.claude/plugins/marketplaces/axiom/plugins/axiom-repos/skills/story-author/scripts/wit_write.py" --help
```

## Updates

With `autoUpdate` on, Claude Code checks for updates in the background a few minutes after the first message of each session. When a plugin updates, it shows `Plugin updated: ... Run /reload-plugins to apply`. Run `/reload-plugins`, or start a new session, to use the new version. The session you are in keeps the version it started with.

To see which version you have, run `/plugin`, or `claude plugin list`.

To update by hand:

```bash
claude plugin marketplace update axiom
claude plugin update axiom-design@axiom
claude plugin update axiom-engineering@axiom
claude plugin update axiom-repos@axiom
claude plugin update axiom-databricks@axiom
claude plugin update axiom-comms@axiom
```

What changed in each version: [CHANGELOG.md](CHANGELOG.md).

**A plugin added to the marketplace after you installed** is not installed for you: auto-update only refreshes the plugins you already have. `axiom-comms` is one. Run the installer again, or `claude plugin install axiom-comms@axiom --scope user`.

## Communication rules in every session

`axiom-comms` adds the team's communication rules to every Claude Code session: the answer first, one idea per line, short common words, lists of five or fewer, choices ranked with a recommendation, and questions that offer a default. It does this with a `SessionStart` hook, because a skill loads only when a task matches it and these rules apply to every reply. The rules are about 300 tokens, in `assets/comms-rules.md` of the plugin.

- **Check it:** start a new session and ask "what communication rules are you following?"
- **Rewrite a long text to the rules:** `/axiom-comms:comms`
- **Turn the hook off for one machine:** set the environment variable `AXIOM_COMMS` to `off`, or disable the plugin (see "Opt out or uninstall")
- **Change the rules:** edit `plugins/axiom-comms/assets/comms-rules.md` in this repo and open a PR. A test keeps the file within its size limit

## Set up a solution repo

Run `/axiom-repos:init-solution` from your solution repository to set up `.teamwork/`. On first setup, confirm the GitHub or Azure DevOps provider suggested by `origin` or choose the other provider. Setup prepares `project.json` and offers a roster and a version-check hook stub. It previews every write and waits for approval. Review the resulting files and commit them.

For GitHub, install the [GitHub CLI](https://cli.github.com/) and sign in with `gh auth login --hostname github.com` or provide a credential through the CLI environment. Setup reports the effective login and credential source, checks repository visibility, and omits email from new public rosters. In a GitHub repository, `git-branching`, `pull-requests`, `pr-reviews`, `repo-project`, and `story-author` work through `gh`, and boards, backlogs, and iterations are Azure DevOps only. A fine-grained token needs write access to Contents and Pull requests, and read access to Issues, Actions, and Commit statuses. Creating, updating, or commenting on an issue also needs write access to Issues. GitHub offers no Checks permission for fine-grained tokens, so reading PR checks on a private repository may need a classic token or a `gh auth login` sign-in.

Repeat setup honors the saved provider, including Azure DevOps configured through the legacy `organization` field even when `origin` is on GitHub. Each solution has one provider for these skills. Selecting Azure DevOps keeps Azure DevOps work-item and board operations available. GitHub pull requests still use GitHub's own tools. Setup can add missing provider settings after approval, and linking only a vault needs no provider sign-in.

A solution can override a default by adding the file below. Add one only when the solution's rules differ.

| Override | Replaces the default of |
|---|---|
| `.teamwork/templates/{type}.md` | the work-item template of that type in `axiom-repos:story-author` |
| `.teamwork/workflows/git/branch-strategy.md` | `axiom-repos:git-branching` |
| `.teamwork/workflows/git/create-pr.md` | `axiom-repos:pull-requests` |
| `.teamwork/workflows/git/review-pr.md` | `axiom-repos:pr-reviews` |
| `.teamwork/workflows/databricks/query-policies.md` | adds rules to `axiom-databricks:databricks-query-policy` (restricted profiles, row limits, required filters, disallowed statements) |

If the solution uses Databricks, `init-solution` also writes `.teamwork/databricks.json` (the profile-to-warehouse map) through `axiom-databricks:databricks-query-policy`. Bundles, pipelines, queries, auth, and the rest of Databricks use the official `databricks` plugin's skills, not skills from this marketplace.

The `axiom-repos:pull-requests` gate runs `.teamwork/hooks/check_version_bump.py` before a PR. The scaffolded stub does nothing, and the gate says "no version policy defined for this solution" until the solution implements its own rule in it.

## Set up a design vault

`axiom-design` keeps a project's designs, decisions, requirements, and lexicon in a design vault: an Obsidian folder the team shares, usually a synced OneDrive library. A vault that follows schema v2 has the same folders in every project.

**Create one.** In the project's repo, run `/axiom-design:vault-init`. It asks a few questions, builds the vault from the plugin's templates, writes a charter, stakeholders, and requirement notes, and links the repo and your workstation to it. It commits nothing: review `.teamwork/` and commit it.

**Two settings link a repo to its vault.**

| What | Where | Committed? |
|---|---|---|
| Which vault the repo uses (its name, never a path) | `"vault": {"name": "my-project"}` in `.teamwork/project.json` | Yes |
| The vault's path on your workstation | `DESIGN_DOCS_VAULT` under `env` in the repo's `.claude/settings.local.json` | No |

A vault's path differs from one workstation to the next, so it is never committed. Your `.claude/settings.local.json` looks like this:

```json
{
  "env": {
    "DESIGN_DOCS_VAULT": "{full path of the vault folder}"
  }
}
```

On Windows, double each backslash (`C:\\Users\\...`). Start a new session after you change it.

**Several projects in one vault.** Run `/axiom-design:vault-init` in the second project's repo, or in one that already uses the vault, and ask it to add a project. Each project keeps its own charter, repos, and settings. Everyone who shares the vault needs `axiom-design` 2.2.0 or later first. From then on, each open change names the repo it is built in.

**Joining a project that has a vault.** Pull the repo, sync the team's library, and run `/axiom-design:vault-init` once. It sees the vault's name in `.teamwork/project.json`, asks where the folder is on your machine, checks it is the right vault, and writes your `.claude/settings.local.json`.

**How skills find the vault.** The working folder first, if it is inside a vault. Otherwise `DESIGN_DOCS_VAULT`, which is used only when it points at a design vault. When the repo names its vault, a path to a different project's vault, or to a legacy vault, is refused, so a value left over from another project or from an earlier install cannot send notes to the wrong place. A `DESIGN_DOCS_VAULT` in `~/.claude/settings.json` works as a default for repos whose own `settings.local.json` sets none.

**Keep it current.** `/axiom-design:vault-update` refreshes the vault's schema, templates, script, and universal lexicon from the plugin, and shows what would change first. `/axiom-design:vault-lint` checks the notes against the schema. `/axiom-design:vault-impact` lists what to review when a note changes. `/axiom-design:vault-brief` writes a short brief for a named audience from the notes' summaries. `/axiom-design:vault-inbox` captures a raw idea into the inbox and triages the inbox into typed notes. `/axiom-design:note-review` answers the comments in any note, and checks a note before a person accepts it. `/axiom-design:lexicon` adds a term, and checks a draft for words the lexicon says to avoid. `/axiom-design:capability` writes what a part of the product does today, as a stub or in full, and checks it against the code. `/axiom-design:change` writes a change (the tasks that merge as one pull request) with a note per task, and says where it stands in one line. `/axiom-design:vault-close` closes a change after its PR merges: it writes the parts the change names, a release note, and the close.

**Legacy vaults** (`Designs/`, `ADRs/`, `UX/`) keep working with `design-docs` and `ux-flow`. The vault skills above need schema v2. To move a legacy vault to schema v2, run `/axiom-design:vault-upgrade`: it copies every note into a new vault, shows a dry run first, and never changes the legacy vault.

## Personal skills and variants

Keep your own skills in `~/.claude/skills/`. Plugins never touch that folder. Team skills always carry their plugin's prefix (`axiom-design:design-docs`), so a personal skill with the same short name loads beside the team one, not over it. To customize a team skill, copy it into `~/.claude/skills/` **under a new name** and edit the copy. Never edit `~/.claude/plugins/`.

## Opt out or uninstall

- **Turn one plugin off:** `claude plugin disable axiom-design@axiom`, or set `"axiom-design@axiom": false` under `enabledPlugins` in `~/.claude/settings.json`. The installer leaves a plugin you set to `false` as it is.
- **Undo the installer's settings change:** copy the backup it named (`settings.json.bak-{date}`, next to `settings.json`) back over `settings.json`.
- **Remove everything:** `claude plugin marketplace remove axiom`, which uninstalls its plugins. Then delete the `axiom` entry from `extraKnownMarketplaces` and `DESIGN_DOCS_VAULT` from `env` in `~/.claude/settings.json`. The official `databricks` plugin stays unless you remove it with `claude plugin uninstall databricks@claude-plugins-official`.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `marketplace add` fails with no prompt, or a sign-in page error | git cannot reach the repo | Make `git ls-remote https://github.com/rustyswayne/axiom-marketplace` work without a prompt, then add again |
| The installer says `claude` is not on `PATH` | Claude Code is not installed, or this terminal was opened before it was | Install Claude Code, open a new terminal, and run the installer again |
| The installer says it cannot read `settings.json` | the file is not valid JSON | It changed nothing. Fix the file or move it aside, then run the installer again |
| The installer cannot find `scripts/install.py` | the marketplace was not added, or Claude Code keeps its files elsewhere (`CLAUDE_CONFIG_DIR`) | Run `claude plugin marketplace add` first. Run `claude plugin marketplace list` and use the folder it shows for `axiom` |
| The installer could not add the official marketplace or the `databricks` plugin | no access to GitHub from this machine | Everything else is installed. Install it later: `claude plugin install databricks@claude-plugins-official --scope user` |
| A skill says no design vault was found | `DESIGN_DOCS_VAULT` is not set in the repo's `.claude/settings.local.json`, the folder it names is not on this machine, or the session started before you set it | Run `/axiom-design:vault-init` to create a vault or link your workstation (see "Set up a design vault"), then start a new session |
| A skill says the vault is for another project, or is a legacy vault | `DESIGN_DOCS_VAULT` points at a different vault than the schema v2 one `.teamwork/project.json` names. A path written by an earlier install is the usual cause | Run `/axiom-design:vault-init` and give it this project's vault folder |
| `vault-update` says this copy would downgrade the vault | a teammate's plugin is newer than yours, and the vault is shared | `claude plugin update axiom-design@axiom`, start a new session, and run it again |
| `uv: command not found` when a skill runs a check | `uv` is not installed or not on `PATH` | Install it (see Prerequisites) and open a new terminal |
| Old skill text still in use after an update | the session loaded the previous version | `/reload-plugins`, or start a new session |
| A skill missing after an update | the plugin copy was not refreshed | `claude plugin update axiom-design@axiom` |
| Each UX skill listed twice | old `build.sh --install` copies in `~/.claude/skills/` | Delete them (see Install) |
| A skill appears twice, plain and as `axiom-...:name`, inside a repo | the repo still carries its own copy of the skill | Expected until that repo drops its copy. Use the `axiom-` name |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).
