# Markdown formatting (Obsidian)

These docs are read in Obsidian, not in a diff viewer. Obsidian ships with **"Strict line breaks" OFF**, so a single newline inside a paragraph renders as a *visible line break* rather than a space. Prose wrapped at 80 or 100 columns therefore appears in Live Preview and Reading mode as ragged mid-sentence breaks — it looks fine in the editor and wrong in the vault.

**Rules:**

1. **One line per paragraph.** Never hard-wrap prose. Let the editor soft-wrap. This is the rule agents break most often, because wrapping looks tidy in a diff.
2. **One line per list item** (wrap only when the item genuinely contains multiple paragraphs, using an indented blank line).
3. **One line per table row, and a full empty line above every table.** A table that follows a text line directly does not render in Obsidian; it shows as raw pipes. Escape a literal pipe inside a cell as `\|`.
4. **Metadata fields stay one per line** (legacy layout only; a schema v2 note keeps these in properties) — `**Status:**`, `**Date:**`, `**Authors:**`, `**Project:**`. These breaks are intentional; the template ends each with two trailing spaces to make the break explicit.
5. **Don't reflow paragraphs you aren't changing.** A targeted edit should touch only its own paragraph — reflowing neighbours destroys review-comment anchors and makes the change unreviewable.
6. **Single spaces between sentences.** Double spaces are invisible in Obsidian but show up as noise in diffs.
7. Code fences, blockquotes/callouts, and Mermaid blocks are exempt — line structure is meaningful inside them.
8. **US English spelling.** Write `normalize`, `recognize`, `behavior`, `analyze`, `catalog`, `center`, `license`, `defense` — not the `-ise` / `-isation` / `-our` / `-re` British forms. This is the second-most-common agent slip after hard-wrapping, and it is invisible to the checker, so it needs a deliberate pass. Quoted material is exempt: reproduce an error string, an API field, or a verbatim excerpt exactly as it appears, even when its spelling is British.

**Check it before you finish.** Run the bundled checker on every vault file you created or edited:

Paths that start with `../../` are relative to the skill's folder (the one with `SKILL.md`), not to this file. Call scripts by their absolute path from the current working folder, and do not `cd` into the skill.

```bash
uv run "../../scripts/check_md_format.py" "<each note you created or edited>"
```

Exit `0` = clean, `1` = findings printed (file:line-range plus a preview), `2` = bad invocation.

**The checker reports; it never rewrites.** Fix findings by hand. It used to offer a `--fix` flag that joined "prose" paragraphs in place, which silently destroyed indented code blocks, setext (`===`/`---`) headings, multi-line `%% ... %%` review comments, and trailing-double-space hard breaks — none of which its structural detection recognized. That was removed rather than patched: this script runs against the authoritative vault copy with no backup, so a repair pass that can eat content is worse than none. Do not re-add one without a full structural grammar and round-trip tests.

The checker accepts multiple paths, so a review pass that touches a design plus its discussion and snippet docs can verify all three at once.
