---
name: vault-close
description: "Close a change in a schema v2 design vault: draft the update to each note it names (a capability part, requirement, principle, or design part, or none) and the three answers while its pull request is open, then after the merge write each note as it reads now, set a capability part's verified date, write the release note, and set the change closed. Asks a note's owner only when the intent no longer matches the code. Use when: a change's PR is opened or reviewed and its close needs drafting, a PR merged and the change waits for its close, someone asks what is waiting to be closed, or a change with no code is ready to close by approval. Activates for close, close the change, apply the close, draft the close, three questions, release note, closes waiting, merged not closed, vault.py close. Not for writing or building a change (axiom-design:change) and not for opening the PR (axiom-repos:pull-requests)."
---

# Vault close

A merged change is not finished. The close finishes it: the notes it names say what is true now, and a release note records what changed. A change may name a capability part, a requirement, a principle, or a design part, or none at all: a spelling fix alters no description and still closes. Only the close sets a change `closed`, and lint fails one whose close was not applied.

## 1. Find the vault, and read the rules

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" schema
```

- It must print `layout: v2`, and the schema must list `release`. A vault on an older schema needs `axiom-design:vault-update` first: say so and stop.
- On exit 3 or 4, offer `axiom-design:vault-init`. Exit 2: show the message.
- Read `<vault>/_meta/schema.md` once per session.

## 2. Draft, while the PR is open

Steps 1 to 5. The draft sits in the change note. Redo it for whatever a review round changes.

1. **Check.** List what to re-read:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" close <change> --check
   ```

   A `closed since` line means another change closed against the same note after this one began. Read that note as it reads now before you draft. An `alters | no note named` line means the change names nothing: ask which notes it altered. "None" is an answer; then the Delta says "None." and there is nothing to update.
2. **Draft each note's update** under its heading in the change's Delta: what the note will say after the merge, current state only.
3. **Run the tests the change touches**, and the evals of each skill whose wording changed. A change to a managed file of the vault kit bumps `schemaVersion`. A rule the change adds cites the test that proves it; for a line with no test, check that each file, job, table, or setting it names exists.
4. **Answer the three questions** under `## Close` in the change, one line each after its question. "Nothing" is an answer; write it.
   1. What can the product do now?
   2. What must someone running it do differently?
   3. Who must be told, and what must be migrated?
5. **Move out standing knowledge.** Propose a principle for each rule, a term for each definition, and a research note for each platform fact the change stated. The person picks.

Answer and draft on what will merge, not on what was planned. A deferred item appears in neither.

## 3. Apply, after the merge

Steps 6 and 7. Find what waits:

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" close --pending
```

For each line, check its branch or PR in git and on the repo's provider: ADO, or GitHub with `gh pr view`. Report the ones already merged.

6. **Write each note the change names.** Open it as it reads now, and apply the Delta to that text. Never paste a draft written before another close changed it. On a capability part, set `verified` to today; other notes have no `verified`. A change that names none skips to the release note. Then write the release note, which goes beside the change in its folder:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" close <change> --release
   ```

7. **Finish.** Set on the change `status: closed`, `closed_on` (today), `merged_by` (who completed the PR), and `approved_by` (the PR's reviewers who approved, or a permitted self-approver recorded under the rule below). Read the merger and reviewer approvals from the PR: from ADO, or on GitHub with `gh pr view <number> --repo github.com/{owner}/{repo} --json mergedBy,reviews`, with `{owner}` and `{repo}` from `github` in `.teamwork/project.json`. A GitHub reviewer approved when their latest review whose state is `APPROVED`, `CHANGES_REQUESTED`, or `DISMISSED` is `APPROVED`; a later comment review does not remove the approval. On ADO, completing the PR moves the story to `Resolved`; a person moves it to `Closed`. On GitHub, merging into the default branch closes the linked issue. When the change names an epic in `epic`, write the epic's status from its changes, as `axiom-design:change` says: closing its last open change closes the epic.

Touch only the notes the change names, the change, its epic's status, and the release note.

### Project-authorized self-approval

Read `allowSelfApproval` in the current vault's `_meta/vault.json`. When the file has a `projects` list, use the entry of the project whose `repos` holds the change's `repo`; the setting at the top and the other projects' settings do not apply. A change with no `repo` uses the only project when there is one. When no project holds the repo, self-approval is off. Only the Boolean `true` permits a change author to approve their own change. The setting defaults to `false`. With self-approval off, wait for an independent approver before closing. When an opted-in author explicitly approves the change, record their name in `approved_by` and cite the approval in the note. For a code change, verify the PR merge separately. A merge or a request to close a change alone does not establish approval. GitHub and Azure DevOps continue to enforce their own PR rules.

## 4. When the merged code differs from the draft

The effort matches what is at stake. Ask one question: does a rule, a promise, or what a user sees now differ from what the reviewers approved?

| The difference | Who confirms | How |
|---|---|---|
| Wording or detail; the approved meaning holds | Nobody | Apply it, and list it under Close |
| You fixed something while building, and the person working with you agreed in the session | That person, already | Record `confirmed_by` with the name and date |
| The intent no longer matches the code | The note's owner | Show the approved line beside the new one, and wait |

## 5. A change with no code

It has `closes_by: approval` and no PR. The owner of each note it names approves in the change note. A change that names no note needs another owner's approval unless its author is allowed to self-approve under the project rule above. Draft as above, then wait for any outstanding approvals. With every approval written, apply as in step 6, set `approved_by`, and leave `merged_by` empty.

## 6. Check before you report

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<each note you wrote>"
```

Report the notes updated, the release note, any revision made after the merge with who confirmed it, and anything still waiting for an owner.

## Not this skill's job

- Writing or building a change: `axiom-design:change`.
- Opening the PR and writing its description: `axiom-repos:pull-requests`, which carries this draft.
- Writing a capability that does not exist yet: `axiom-design:capability`.
