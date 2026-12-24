---
name: vault-update
description: "Refresh a design vault's managed files from this plugin: the schema, note templates, vault.py, the universal lexicon, and the managed views, plus any missing seed file. Shows what would change first and never touches project notes. Use when: lint says a managed file was edited or the schema version differs, the plugin was updated, a view or template is missing, or after the team changes the schema. Activates for update vault, refresh vault, vault out of date, schema version mismatch, managed file edited, missing template. Not for creating a vault (axiom-design:vault-init) or fixing notes (axiom-design:vault-lint)."
---

# Vault update

Bring a v2 vault's managed files up to this plugin's version. Project notes are never changed.

| Kind | Files | What update does |
|---|---|---|
| Managed | `_meta/schema.md`, `_meta/schema.json`, `_meta/templates/`, `_meta/scripts/vault.py`, `20-lexicon/universal/`, and the managed views in `90-views/` (the list is in schema section 9) | Overwrites them with the plugin's copy. A view the engineer edited is lost |
| Seeded | `CLAUDE.md`, `README.md`, `home.md`, `.obsidian/templates.json` | Adds one that is missing. Never overwrites one |
| Project | every other note, and the project's own keys in `_meta/vault.json` | Nothing |

**Everyone who shares the vault updates the plugin first.** An older plugin does not know the rules of a newer vault, and may misread its notes. Before you apply an update that raises the schema version, ask whether the others have the new plugin.

## Workflow

### 1. Find the vault

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
```

When the user names the vault folder, pass it: `find_vault.py --start "<folder>"`.

- **`layout: v2`:** carry on with the `vault:` folder.
- **`layout: v1`:** a legacy vault has no managed files. Stop and say so.
- **Exit 3 or 4:** this workstation has no path to a vault, or the path points at another project's vault. Offer `axiom-design:vault-init`, which links the workstation.
- **Exit 2:** `.teamwork/project.json` has a `vault` entry that cannot be used. Show the message; keep only `name` (and `setting`) there.

### 2. Show what would change

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" update --dry-run
```

Show the list as it is printed. Then say what each kind of line means for this run:

- **`update`** on a managed file: the vault's copy differs. If lint reported it as edited by hand, that edit is lost. Ask whether the edit should go to the plugin as a PR first.
- **`add`:** a new template, term, view, or seed file, or a folder every vault has, such as `45-capabilities/` or `55-changes/`. A new folder is empty; nothing moves into it until step 4.
- **`update`** on a managed view: the vault's copy of a view differs from the plugin's. Say that a change made by hand to the view is lost, and ask whether it should go to the plugin as a PR first. The first update after a vault moves to a schema that manages the views will list every view whose copy differs.
- **`stale`:** a managed file the plugin no longer ships. Update leaves it. Check that no note links to it before the engineer deletes it.
- **"This copy would downgrade the vault":** the vault's schema, or the plugin version its files came from, is newer than this copy of the plugin. A vault is shared, and someone else's plugin is ahead. Stop: the engineer updates the plugin (`claude plugin update axiom-design@axiom`), starts a new session, and runs this again. Never work around it.
- **"A major version needs an upgrade":** the vault's schema is a different major version. Stop. An update cannot do this.

"Nothing to update." means the vault is current. Stop there.

### 3. Apply, after approval

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" update
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
```

A new universal term can add an `avoid` word, so lint may now warn about notes that were clean. Report those; fix them with `axiom-design:vault-lint` if the engineer asks.

### 4. Bring old notes forward, after approval

An update never edits a project note, so a note keeps the shape of the template that made it. Each note records that template's version in `schema`. List the notes that lag:

```bash
uv run "<vault>/_meta/scripts/vault.py" "<vault>" migrate --dry-run
```

Each line names a note, its stamp (or `no stamp`), the version it would reach, and what would be added. A line starting `move` either moves a note to a new folder or turns a change request into a change. From 2.8.0, capabilities live in `45-capabilities/`, and changes, their tasks, and their release notes in `55-changes/`, so `migrate` moves each note out of `1-product/capabilities/`, `2-work/`, and `3-record/releases/` and removes those folders once empty. Before applying, tell the engineer in plain words which folders go away and where their notes land; links still work, because they name notes, not paths. A `skip` line names a file `migrate` leaves where it is: a note of another type, a release note whose change it cannot find, a file that is not a note beside a release note, or a note whose new place already holds a file, in which case everything in that capability's or change's folder stays with it. Say each one, for the engineer to move by hand; its old folder stays until it is empty. A v2 change request (`CHG-nnn` in `10-project/`) moves into `55-changes/` as a change: an open one is rewritten into the new shape, and a finished or rejected one keeps its text and its stamp. Finished notes are never brought forward. A line that says `keeps {stamp} (repo is {name})` is a finished change that gets its `repo` and nothing else. While the vault has one repo, `migrate` writes it on every change that names none, so ask whether any change belongs to another repo before you apply it. Show the list, and apply it only after the engineer approves:

```bash
uv run "<vault>/_meta/scripts/vault.py" "<vault>" migrate
uv run "<vault>/_meta/scripts/vault.py" "<vault>" lint
```

"Every note is current." means there is nothing to do. `migrate` never touches a managed file.

### 5. Report

List what changed, the schema and plugin version now stamped in `_meta/vault.json`, how many notes were migrated, any stale file, and any new lint finding.

## Taking a new version of a seed file

`home.md`, the vault `README.md`, and `CLAUDE.md` belong to the project once written, so update will not replace them, and a change the plugin makes to one reaches only new vaults. For example, an existing vault's `home.md` has no Inbox section until the engineer pastes in `## Inbox` with `![[inbox.base#Waiting]]` under it, or deletes `home.md` and runs update again. A `.base` file that is not one of the managed views is also the project's own, and is never touched. To take the plugin's newer copy, the engineer deletes the vault's file and runs update again. Say what the new copy changes before suggesting this, and never delete it for them without being asked.

## Files in this skill

- `<skill-dir>/../../scripts/vault.py`: `update` and `lint`; the vault's own copy runs `migrate`
- `<skill-dir>/../../scripts/find_vault.py`: finds the vault
- `<skill-dir>/../../assets/vault/`: the managed and seed files. To change one, change it in the marketplace repo and open a PR
