---
name: vault-init
description: "Create a new design vault (schema v2) for a project, link the project's repo to it, or link one workstation to a vault a teammate already made. Runs a short interview, builds the fixed folders, templates, views, and universal lexicon from this plugin, writes a charter, stakeholders, and requirement notes, records the vault's name in the repo's .teamwork/project.json, and saves the vault's path in the person's own .claude/settings.local.json. Use when: starting a design vault for a project, a skill reports that no design vault was found or that the path points at another project's vault, or a teammate needs to point their machine at the team's vault. Activates for init vault, new vault, set up vault, create design vault, link vault, no design vault found, DESIGN_DOCS_VAULT not set. Not for refreshing an existing vault (axiom-design:vault-update)."
---

# Vault init

Build a design vault that follows schema v2, link the repo to it, and link this workstation to it. One interview, one set of files, nothing committed for the engineer.

The folders, templates, views, script, and universal lexicon come from this plugin. They are the same in every project, so never write them by hand: `vault.py init` copies them.

## Where things are stored

| What | Where | Committed? |
|---|---|---|
| Which vault the repo uses (its name, never a path) | `"vault": {"name": "..."}` in `.teamwork/project.json` | Yes |
| The vault's path on this workstation | `DESIGN_DOCS_VAULT` under `env` in `.claude/settings.local.json` | No |

A vault's path differs from one workstation to the next, so it never goes into `.teamwork/`, `.claude/settings.json`, or any other committed file.

## Rules

- **Never overwrite.** `init` refuses a folder that is already a vault, and a folder that already has a file where the vault kit goes (`_meta/schema.md`, a template, a universal term). It keeps every other file that is already there.
- **Never invent an answer.** A name, number, or date the engineer did not give is asked for, or left as an open question with an owner.
- **Show before you write** the project notes (step 4) and anything in the repo (steps 5 and 6). Commit nothing.
- **No secrets** in the vault or the repo files.

## Workflow

### 1. Check what exists

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
```

| Result | Meaning | Do |
|---|---|---|
| Exit 0, `layout: v2` | This workstation already finds a v2 vault | Stop. Offer `axiom-design:vault-update`. If `.teamwork/project.json` has no `vault` entry, offer step 5 only |
| Exit 0, `layout: v1` | A legacy vault is in use | Say so. Ask whether to build a new v2 vault beside it. Never build inside it |
| Exit 3, and the message names the repo's vault | A teammate made the vault; this workstation has no path to it | Go to step 6 only |
| Exit 3, no vault named | No vault yet | Carry on with step 2 |
| Exit 4 | The saved path points at another project's vault, or at a legacy vault when the repo names a schema v2 one | Say which, then go to step 6 only |
| Exit 2 | `.teamwork/project.json` has a `vault` entry that cannot be used | Show the message. The fix is to keep only `name` (and `setting`) there |

For a new vault, ask where it goes. Recommend a new, empty folder in a library the whole team can sync.

### 2. Interview (three rounds at most)

Each round has three questions or fewer. Each question says why it matters and offers a default. A vague answer ("fast", "later") gets one follow-up that asks for the number, example, or date.

1. **Project:** the project name (default: the repo name), the repo URL (default: `git remote get-url origin`), and three to seven areas, as short nouns (for example `api`, `ui`, `data`). Areas are the only tags notes may use.
2. **People:** who owns the vault, and who fills each role that applies (product manager, UX, visual design, architect, developer, operations). A role with no person stays "TBD" with an owner for filling it.
3. **Quality needs:** which of these apply, and the number or test for each: uptime, data volume and growth, PHI handling, sign-in model, latency of the main task, cost ceiling, supportability. "Does not apply" is a valid answer and writes nothing.

### 3. Build the vault

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault folder>" init --project "<name>" --repo "<url>" --areas area1,area2
```

It creates the folders, copies the managed and seed files, and writes `_meta/vault.json`. The `--project` value is the vault's name. Read `<vault>/_meta/schema.md` once before writing any note.

### 4. Write the project notes

Use the templates in `<vault>/_meta/templates/`. Show the notes, get approval, then write:

- `10-project/charter.md` from `project.md`: purpose, scope, success measures, constraints.
- `10-project/stakeholders.md` (`type: project`): one table row per person, with role and what they decide.
- `30-requirements/REQ-nnn-{slug}.md` from `requirement.md`: one per quality need that applies, with `kind: non-functional`, its `quality`, and the number or test as the fit criterion.
- In `_meta/vault.json`: fill `ado` (organization, project, team, board) and trim `roles` to the ones in use. This file belongs to the project.

Every note gets a `summary` of 30 words or fewer. Put the summary in double quotes when it contains a colon.

### 5. Link the repo (once per repo)

Skip this step when the working folder is not a git repo.

Run `axiom-repos:init-solution` and give it the vault's name. It adds `"vault": {"name": "<name>"}` to `.teamwork/project.json`, after showing the change. If `axiom-repos` is not installed, show the key and let the engineer add it. The engineer commits it, so every teammate's skills know which vault the repo uses.

### 6. Link this workstation (once per person, per clone)

Skip this step when the working folder is not a git repo: there is no repo to link, and work done inside the vault folder needs no link.

1. Ask for the vault folder on this machine, unless step 3 just created it.
2. Check it before saving it:

   ```bash
   uv run "<skill-dir>/../../scripts/find_vault.py" --vault "<vault folder>"
   ```

   Exit 3 means the folder is not a vault. Exit 4 means it is another project's vault, or a legacy vault. In both cases say so and ask again. On exit 0, the `setting:` line is the variable this repo reads.
3. Show the change, then add that variable under `env` in the repo's `.claude/settings.local.json`, keeping every other key:

   ```json
   { "env": { "DESIGN_DOCS_VAULT": "<full path of the vault folder>" } }
   ```

4. Run `git check-ignore .claude/settings.local.json`. If git does not ignore the file, say so and offer to add it to `.gitignore`.
5. Say that the variable is read when a session starts, so the engineer starts a new session before using the other vault skills.

### 7. Lint and report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault folder>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you wrote>"
```

Fix every error. Then report: the vault folder, each note written, each repo file changed, any open question with its owner, and a reminder to review and commit `.teamwork/`. Say that each teammate runs this skill once to link their own workstation (step 6). Point to `home.md` as the start page in Obsidian.

## Files in this skill

- `<skill-dir>/../../scripts/vault.py`: `init`, `lint`, and the other vault commands (shared with `axiom-design:vault-update`, `axiom-design:vault-lint`, and `axiom-design:vault-impact`)
- `<skill-dir>/../../scripts/find_vault.py`: finds the vault, and checks a folder before its path is saved
- `<skill-dir>/../../assets/vault/`: the files `init` copies. Do not copy them by hand
