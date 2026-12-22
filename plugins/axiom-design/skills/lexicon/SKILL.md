---
name: lexicon
description: "Keep a project's words consistent through the lexicon of its schema v2 design vault: add or change a term (one note per word, with the synonyms that are fine and the words to avoid), check a draft or any text file for words the lexicon says not to use, and find where a term is used before its meaning changes. Use when: a word is being used with two meanings, a new name is coined for something, someone asks what a term means or which word to use, a draft needs checking against the team's vocabulary, or a term should be renamed or replaced. Activates for lexicon, glossary, add a term, define this word, which word do we use, terminology, check wording, avoid words, rename a term."
---

# Lexicon

One note per word, in `20-lexicon/`. A term says what the word means here, which synonyms are fine (`aliases`), and which words not to use for it (`avoid`). Lint then flags an avoided word wherever it is written, so the vocabulary holds without anyone policing it.

There are two layers:

| Layer | Where | Who changes it |
|---|---|---|
| Universal | `20-lexicon/universal/` | The marketplace maintainers. It is the same in every project and is overwritten by `axiom-design:vault-update`. Never edit it in a vault |
| Project | `20-lexicon/` | The project, with this skill |

## Find the vault and read the terms

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"   # add --start "<folder>" when the user names the vault folder
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --type term --all
```

`find_vault.py` must print `layout: v2`; a legacy vault has no lexicon. On exit 3 or 4, offer `axiom-design:vault-init`. Exit 2 means `.teamwork/project.json` has a `vault` entry that cannot be used: show the message, and keep only `name` (and `setting`) there. The index gives one line per term with its summary, its aliases, and its avoid words. Read that, not the notes.

## Answer "which word do we use?"

Look for the word in the index: as a term's name, in its aliases, or in an avoid list.

- **It is a term or an alias:** give the term's summary.
- **It is in an avoid list:** say which term to use, and why if the term's note says.
- **It is not there:** say so. Offer to add it if the word matters to the project.

## Add a term

1. **Check it is new.** No term with that name or alias. If the word exists with another meaning, the new note carries its context in parentheses: `stage (ux flow)`, `stage (pipeline)`.
2. **Agree the meaning** with the engineer in one sentence, and ask which other words people use for it. Each is either fine (`aliases`) or to be avoided (`avoid`). Never guess an avoid word: banning a word changes how everyone writes.
3. **Write the note** from `<skill-dir>/../../assets/vault/managed/_meta/templates/term.md`, as `20-lexicon/{term}.md`:
   - `scope: project`, and `context` when the word has another meaning elsewhere
   - `summary`: one sentence, 30 words or fewer
   - **Means**, **Not**, and **Example**, in 200 words or fewer
4. **Lint**, because a new avoid word can flag notes that were clean:

   ```bash
   uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
   ```

   List the notes it now flags. Fix them only if asked (`axiom-design:vault-lint`).

**Replacing a universal term.** When the project uses a different word for something a universal term covers, the project term lists the universal one under `supersedes`. The universal term's avoid words then stop being flagged in this vault. Do not edit or delete the universal note.

**Proposing a universal term.** A word every project needs goes to the marketplace repo as a PR, in `plugins/axiom-design/assets/vault/managed/20-lexicon/universal/`. Say so; do not write it into the vault's `universal/` folder. A universal term ships with `status: accepted`, because the PR review is its acceptance. `axiom-design:vault-init` and `axiom-design:vault-update` copy it into a vault with that status, so it does not appear in the vault's review queue.

## Change a term

A term's meaning is used wherever its word is written, so check first:

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" impact "<term>"
```

`term-use` lines are notes that use the word or an alias; `mention` lines link to the term. Show the list before changing the meaning.

- **A sharper definition:** edit the note. Nothing else moves.
- **A new word for the same thing:** rename the note, move the old word to `avoid`, and list every note that uses it. Links are by name, so ask before renaming.
- **The word is retired:** set `status: dropped`. A dropped term bans nothing.

## Check a draft

Any text file works: a note, a message, a PR description.

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lexcheck "<file>"
```

Each line names the file, the line number, the word, and the term to use. Text in code spans and code blocks is skipped. Report the lines. Replace the words only when asked, and leave quoted text as it is: a quotation keeps the speaker's word.

For text that is not in a file, write it to a temporary file outside the vault, check that, and delete it.

## Files in this skill

- `<skill-dir>/../../scripts/vault.py`: `index`, `impact`, `lint`, and `lexcheck` (shared with the other vault skills)
- `<skill-dir>/../../scripts/find_vault.py`: finds the vault
- `<skill-dir>/../../assets/vault/managed/_meta/templates/term.md`: the term template
- `<skill-dir>/../../assets/vault/managed/20-lexicon/universal/`: the universal terms, as shipped
