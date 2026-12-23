---
name: vault-upgrade
description: "Upgrade a legacy design vault (Designs/, ADRs/, UX/ folders, dated file names, status in tags and body lines) to vault schema v2 by copying every note into a new v2 vault with a bundled script. The legacy vault is never changed, so it stays as the rollback. Then helps a person finish what a script cannot: summaries, notes the script could not place, and links that no longer resolve. Use when: moving a project from the old design-docs vault to the v2 structure, a skill reports layout v1 and the team wants the v2 skills, or checking what an upgrade would do before running it. Activates for upgrade vault, migrate vault, convert legacy vault, move to schema v2, legacy design-docs vault, layout v1."
---

# Vault upgrade

Copy a legacy design vault into a new schema v2 vault. The script does the mechanical part: places, names, status, links. A person then confirms what only a person knows: what each note is about, and what to do with the leftovers.

**The legacy vault is only read.** Nothing in it is changed, moved, or deleted. If the upgrade is wrong, delete the new folder and nothing is lost. Say this at the start, and never offer to "upgrade in place".

## What goes where

| Legacy | Schema v2 |
|---|---|
| `Designs/{date}-{slug}.md`, also under `_archive/` and `Deferred/` | `50-designs/{slug}/{slug}.md`. Archived work keeps its status; deferred work is `parked` |
| A design's `## Implementation Plan` section | Its own part, `{slug}.plan.md`, as it was written. It is kept to read, not to build from |
| A design's `## Status History` table | Into the design's log |
| A design whose `umbrella:` names another design | A part of that design, `{hub}.{slug}.md` |
| `Designs/_discussions/` | `{slug}.log.md`, kept as written. A design with several review logs gets them all in its one log |
| `Designs/_snippets/`, `Designs/_ux/` | `{slug}.snippets.md`, `{slug}.ux-companion.md` |
| `ADRs/ADR-nnn-{slug}.md` | `60-decisions/`, same name and number. "Superseded by" becomes a `supersedes` link |
| `UX/{date}-{slug}/` | `{slug}.ux.md` and `{slug}.ux-N-{stage}.md` in `50-designs/{slug}/` |
| `UX/UX Principles.md` | One note per principle in `40-principles/` |
| `+/` | `00-inbox/` |
| A root note tagged `type/project` | `10-project/` |
| `Index/`, `Templates/`, the UX guide notes and view | Not copied. The views and this plugin replace them |
| Anything else | `00-inbox/`, listed for review |

Status moves into the `status` property (implemented becomes `done`, abandoned `dropped`, deferred `parked`, in review `proposed`). Dates leave the names and go into `created`. Links are rewritten to the new names, Markdown links to notes included. Every copied note carries `legacy: true`.

## Workflow

### 1. Find both folders

- **The legacy vault:** the folder with `Designs/`. If the user does not name it, run `find_vault.py`; `layout: v1` gives it.
- **The new vault:** a new or empty folder beside it, in the same shared library. Never inside the legacy vault. Agree its name, and the project name, with the engineer.

### 2. Dry run first, always

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/vault_upgrade.py" "<legacy vault>" --to "<new vault>" --dry-run
```

It writes nothing. Go through the report with the engineer:

- **Would copy:** the old path and the new path of every note. Check a few designs you both know.
- **Not copied:** confirm nothing in `Index/` or `Templates/` is still needed.
- **Sent to 00-inbox/:** notes the script could not place. Decide now whether any should be something else.
- **Names that collided:** two legacy notes that would get the same name. The second gets a number; say which is which. An archived design that shares a slug with an active one gets the number, and keeps its own folder, parts, and log.
- **Properties dropped:** legacy properties with no place in schema v2, such as `milestone`, with how many notes had each. The legacy vault still has them. Ask whether any should be carried by hand.
- **Status not recognized:** the legacy word, and the default it got.

For a large vault, upgrade a few designs first to see the result: add `--only slug,slug` (the design's name without its date). Decisions, principles, and loose notes come with the full run.

### 3. Run it, after approval

```bash
uv run "<skill-dir>/../../scripts/vault_upgrade.py" "<legacy vault>" --to "<new vault>" --project "<project name>"
```

It creates the new vault if it is not one yet, copies the notes, and lints the result. Exit 1 means the new vault has lint errors: the report lists them, and `axiom-design:vault-lint` fixes them. A note that already exists in the new vault is never overwritten, so running it again only adds what is missing.

### 4. Finish what the script cannot

Work through the report's **Needs a person** list in this order. Stop after each group and check with the engineer.

1. **Summaries, active notes first.** A legacy note has no `summary`. For each active note, read its first section, draft one sentence of 30 words or fewer, and add a `## TL;DR` of five bullets or fewer. Show them in batches of about ten for the owner to confirm, then write them and remove `legacy: true` from each confirmed note. Closed notes can wait.
2. **The inbox.** For each note in `00-inbox/`, propose its type and place, or that it be deleted.
3. **Links that no longer resolve.** Most point at notes that never existed, or at a note outside the vault. Propose the closest note, or plain text.
4. **Tags.** Legacy topic tags were dropped. Propose the vault's areas from them, add the areas to `_meta/vault.json`, and tag the active designs.
5. **Oversized notes.** Lint warns when a hub or part is over its word budget. Propose which sections become parts, using `axiom-design:design-docs`. This is the slowest step; do it design by design, starting with the ones in active use.
6. **Legacy plans.** A `{slug}.plan.md` copied from a design is phases and durations, kept so that no text is lost. For a design still being built, offer `axiom-design:change` to write the work that is left as changes, then set the plan part `superseded`.

### 5. Switch over

- Link the repo and each workstation to the new vault with `axiom-design:vault-init`.
- Tell the team the legacy vault is read-only from now on. Do not delete it; that is the owner's call, later.
- Run `axiom-design:vault-lint` once more, and report the counts.

## What the script does not do

- It does not write summaries or TL;DRs, or split a long note into parts.
- It does not copy files that are not notes (images, PDFs, canvases). The report lists them; copy the ones that are needed by hand.
- It does not change anything in a repo. `.teamwork/project.json` and each person's settings are step 5.

## Files in this skill

- `<skill-dir>/../../scripts/vault_upgrade.py`: the copy, and its report
- `<skill-dir>/../../scripts/vault.py`: `init` (run by the upgrade) and `lint`
- `<skill-dir>/../../scripts/find_vault.py`: finds the legacy vault
