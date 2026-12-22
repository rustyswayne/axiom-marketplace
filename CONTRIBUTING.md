# Contributing to the axiom marketplace

Every change to a shared skill reaches the whole team, so changes go through a reviewed pull request and ship as a new plugin version.

## 1. Work in your own clone

Clone the repo somewhere ordinary, for example `C:\source\vs\axiom-marketplace` or `~/source/axiom-marketplace`. Never edit the copy Claude Code installed under `~/.claude/plugins/`; it is replaced on every update.

Create a branch from `main` with a short, descriptive name.

## 2. Make the change

| To change | Edit |
|---|---|
| A skill's instructions | `plugins/{plugin}/skills/{skill}/SKILL.md` and its `references/` |
| A script several skills use | `plugins/{plugin}/scripts/` (one copy per plugin) |
| An eval case | `plugins/{plugin}/evals/{skill}/{case}/` |
| A new plugin | a new `plugins/{plugin}/` with `.claude-plugin/plugin.json`, plus an entry in `.claude-plugin/marketplace.json` |

Conventions:

- A skill calls a shared script as `uv run "<skill-dir>/../../scripts/{script}.py"`, where the agent replaces `<skill-dir>` with the skill's absolute folder. Only hooks and MCP config use `${CLAUDE_PLUGIN_ROOT}`.
- A skill names another team skill by its namespaced name, such as `axiom-design:design-docs`.
- Keep prose in US English.

## 3. Test it locally

Load your working copy in place of the installed plugin:

```bash
claude --plugin-dir ./plugins/{plugin}
```

Invoke the changed skills (for example `/axiom-design:ux-flow-trace-check`) and run their scripts the way the skill does. Then run the checks:

```bash
claude plugin validate --strict .
claude plugin validate --strict plugins/{plugin}
uv run plugins/axiom-design/scripts/check_md_format.py {changed .md files}
```

The ux-flow templates live only in `plugins/axiom-design/skills/ux-flow/assets/templates/`. Vaults and eval fixtures keep no copies, so there is nothing to keep in sync. Check that no stray copy has crept in:

```bash
uv run scripts/check_templates.py
```

The PR workflow (`.github/workflows/checks.yml`) runs the same checks, so run them first. Each is a script you can run locally:

```bash
uv run scripts/check_plugin_versions.py --base origin/main   # changed plugin bumps version, has a CHANGELOG entry
uv run scripts/check_skill_refs.py                           # namespaced skill names; links resolve inside the plugin
uv run scripts/test_gates.py                                 # tests for the two scripts above
uv run scripts/test_install.py                               # tests for the installer
uv run scripts/test_wit_write.py                             # tests for the story-author write helper
uv run scripts/test_vault.py                                 # tests for the vault kit (vault.py, find_vault.py)
uv run scripts/test_ux_flow.py                               # tests for trace_check.py and ux_flow_note.py, both layouts
uv run scripts/test_plan_check.py                            # tests for plan_check.py
uv run scripts/test_comms.py                                 # tests for the axiom-comms session hook and its rules file
uv run scripts/test_vault_upgrade.py                         # tests for vault_upgrade.py (a legacy vault copied into a v2 vault)
```

`README.md` is the onboarding document. A PR that changes `scripts/install.py`, or anything an engineer needs before they install (a prerequisite, a setting, a command), must update `README.md` in the same change. The link check covers it.

To try an installer change without touching your own settings, point Claude Code at a throwaway folder with a short path (a long one breaks the git checkout of the official marketplace on Windows), and use `--dry-run` first:

```bash
export CLAUDE_CONFIG_DIR=/tmp/cfg-test        # PowerShell: $env:CLAUDE_CONFIG_DIR = "C:\t\cfg-test"
claude plugin marketplace add ./              # this working copy, in place of the GitHub URL (run from the repo root)
uv run scripts/install.py --dry-run --yes
uv run scripts/install.py --yes
```

Eval cases are optional before a PR because they cost tokens: `claude plugin eval plugins/{plugin} --case "{name glob}"`.

## 4. Version and changelog

Bump `version` in `plugins/{plugin}/.claude-plugin/plugin.json` using semver:

- **patch** (`1.0.1`): wording fixes and small corrections
- **minor** (`1.1.0`): new or changed behavior that existing use still works with
- **major** (`2.0.0`): a renamed or removed skill, or changed setup

Add an entry under the plugin's heading in `CHANGELOG.md`. A change that does not bump the version does not reach anyone, which is fine for repo-only changes such as this file.

## 5. Open the pull request

Push the branch and open a PR to `main`. The PR needs a passing `checks` workflow. After it merges, engineers with auto-update on get the new version within about ten minutes of their next Claude Code session starting. It takes effect after `/reload-plugins` or in the following session.
