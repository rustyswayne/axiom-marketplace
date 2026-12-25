# Claude Code Guide – axiom-marketplace

This repo is the `axiom` Claude Code plugin marketplace for the Axiom team. Engineers install its plugins at user scope, and Claude Code copies them into `~/.claude/plugins/cache/`. This file is for contributors working in a clone of this repo. It is never shipped to users: plugins do not deliver `CLAUDE.md`, so anything users need must be in a skill.

## Layout

- `.claude-plugin/marketplace.json` lists the plugins. Each entry has `name`, `source` (`./plugins/{plugin}`), and `description`, and **no `version`**.
- `plugins/{plugin}/.claude-plugin/plugin.json` is the only file in `.claude-plugin/`. Skills (`skills/{name}/SKILL.md`), agents (`agents/*.md`), commands (`commands/*.md`), hooks (`hooks/hooks.json`), and `.mcp.json` sit at the plugin root and are discovered automatically. A hook command runs a script in `scripts/` through `${CLAUDE_PLUGIN_ROOT}`, and must never block a session: it ends with `|| true`, and the script exits 0 on any failure (`axiom-comms` is the example).
- `plugins/{plugin}/scripts/` holds scripts shared by that plugin's skills. A plugin cannot reach files outside its own folder, so skills that share a script belong in the same plugin.
- `plugins/axiom-design/assets/vault/` is the vault kit that `vault.py init` and `update` copy into a design vault: `managed/` (schema, templates, universal lexicon, the views in `90-views/`; overwritten on update) and `seed/` (home note, vault README, `CLAUDE.md`; written once). A view is managed when its file is in `managed/90-views/`, and the list is in the schema's section 9. The note types, folders, statuses, and word budgets are in `managed/_meta/schema.json`, which every script reads; `schema.md` beside it is the page a person reads, and a test fails when the two disagree. Change the schema only with a decision in the vault and a `schemaVersion` bump in `schema.json` and `schema.md`. Decisions live only in the team's design vault (`60-decisions/`); the repo keeps no copies.
- `plugins/{plugin}/evals/{skill}/{case}/` holds `claude plugin eval` cases.
- `scripts/` holds repo tooling, which is not shipped. `.github/workflows/checks.yml` runs the checks above on every PR to `main`.

## Rules for every change

1. **Bump `version` in `plugin.json`** for any change under `plugins/{plugin}/`, and add a `CHANGELOG.md` entry. Users get an update only when the version changes. Never set `version` in `marketplace.json` too.
2. **Refer to other team skills by their namespaced name**, for example `axiom-design:ux-flow-trace-check`, never by a repo path such as `.claude/skills/...`.
3. **Call bundled scripts through the `<skill-dir>` placeholder:** `uv run "<skill-dir>/../../scripts/{script}.py"` for the plugin's shared scripts, or `uv run "<skill-dir>/scripts/{script}.py"` for the skill's own. Not every harness fills in `${CLAUDE_PLUGIN_ROOT}` in skill text, so use it only in `hooks/hooks.json` and `.mcp.json`. Say once in each file, before the first call, that `<skill-dir>` is the skill's folder, to be replaced with its absolute path, and that the agent must not `cd` there. A bare relative path would resolve against the working folder and could run a solution repo's own script. Never use `python3` (missing on most Windows machines) or a path relative to the working directory.
4. **No secrets, rosters, or tenant data** in any plugin. Solution-specific settings live in each solution repo's `.teamwork/`.
5. **US English** in all prose (`-ize`, `-or`, `-er`). Quoted text is exempt.
6. **Never edit `~/.claude/plugins/`.** That is Claude Code's cache. Change this repo and open a PR.
7. **Update `README.md` in the same PR** as any change to `scripts/install.py` or to what an engineer needs before installing (a prerequisite, setting, or command). Test installer changes with a throwaway `CLAUDE_CONFIG_DIR`, never your own settings (see `CONTRIBUTING.md`).
8. **Bundled scripts use the Python standard library only** (`dependencies = []` in the script header), and never a private package index. A package feed and its credential are solution settings: they belong in the solution repo and its build and deployment pipelines, not in a plugin every engineer installs.

## Before opening a PR

```bash
claude plugin validate --strict .
claude plugin validate --strict plugins/{plugin}
uv run plugins/axiom-design/scripts/check_md_format.py {changed .md files}
claude --plugin-dir ./plugins/{plugin}                     # load it and try the changed skills
uv run scripts/check_templates.py                          # ux-flow templates exist only in assets/templates/
uv run scripts/check_plugin_versions.py --base origin/main  # changed plugin bumps version, has a CHANGELOG entry
uv run scripts/check_skill_refs.py                         # namespaced skill names; links resolve
uv run scripts/test_gates.py                               # tests for the gate scripts
uv run scripts/test_install.py                             # tests for the installer
uv run scripts/test_wit_write.py                           # tests for the story-author write helper
uv run scripts/test_resolve_provider.py                    # tests for how the repo skills find GitHub or Azure DevOps
uv run scripts/test_vault.py                               # tests for the vault kit (vault.py, find_vault.py)
uv run scripts/test_ux_flow.py                             # tests for trace_check.py and ux_flow_note.py, both layouts
uv run scripts/test_comms.py                               # tests for the axiom-comms session hook and its rules file
uv run scripts/test_vault_upgrade.py                       # tests for vault_upgrade.py (a legacy vault copied into a v2 vault)
claude plugin eval plugins/{plugin} --case "{name glob}"   # optional: costs tokens
```

`validate` notes about a missing LICENSE or icon apply only to the public plugin directory, and can be ignored here.

## Workflow

- Branch from `main` with a short, descriptive name.
- Open PRs against `main` in `rustyswayne/axiom-marketplace`.
