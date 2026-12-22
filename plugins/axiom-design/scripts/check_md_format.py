#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check vault markdown for formatting that renders badly in Obsidian.

The main defect this catches is **hard-wrapped prose**. Obsidian ships with
"Strict line breaks" OFF by default, which means a single newline inside a
paragraph renders as a visible line break rather than a space. Prose wrapped at
80/100 columns therefore shows up as ragged mid-sentence breaks in both Live
Preview and Reading mode, even though it looks fine in a diff.

Usage:
    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/check_md_format.py" <file.md> [<file.md> ...]

Exit codes: 0 = clean, 1 = findings reported, 2 = bad invocation.

**Check-only, deliberately.** This script used to offer ``--fix``, which joined
each "prose" paragraph onto one line in place, with no backup. Its structural
detection did not recognize 4-space indented code blocks, setext (``===`` /
``---``) headings, multi-line ``%% ... %%`` review comments, or trailing
double-space hard breaks, so it silently destroyed all four -- de-indenting code
into prose, welding a heading to its underline, and collapsing a reviewer's
verbatim alignment (reproduced in PR 119621 review). Since the skill instructs
agents to run this on vault files, a repair pass that can quietly eat content is
worse than no repair pass: enumerating every structural form correctly is the
hard part, and getting it wrong is unrecoverable. Findings are reported for a
human to fix. Do not re-add an in-place rewriter without a full structural
grammar and round-trip tests.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Lines opening or closing a fenced block. Line structure inside is meaningful,
# so everything between a matched pair is skipped wholesale. The marker's character
# and length matter: a ```text block nested in a ````markdown block is content.
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")

# Block constructs whose line breaks are load-bearing (or already one-per-line).
# A paragraph is only "prose" if none of these match.
STRUCTURAL_RE = re.compile(
    r"""^\s*(
        \#{1,6}\s          # ATX heading
      | [-*+]\s            # bullet list item
      | \d+[.)]\s          # ordered list item
      | >                  # blockquote / callout
      | \|                 # table row
      | -{3,}\s*$          # thematic break / frontmatter delimiter
      | :{3,}              # admonition
      | \[\^[^\]]+\]:      # footnote definition
      | \[[^\]]+\]:\s      # link reference definition
      | <[a-zA-Z/!]        # raw HTML block
      | \*\*[^*]+:\*\*     # metadata field, e.g. "**Status:** Draft"
    )""",
    re.VERBOSE,
)

# An indented code block: 4+ spaces (or a tab) of leading indent on a line that
# isn't a list continuation. Its whitespace *is* the syntax, so it is never prose.
INDENTED_CODE_RE = re.compile(r"^(?: {4,}|\t)\S")

# A setext heading underline. The line above it is the heading text, so neither is
# prose -- joining them destroys the heading entirely.
SETEXT_UNDERLINE_RE = re.compile(r"^\s*(?:={2,}|-{2,})\s*$")

# Obsidian comment delimiters. A `%% ... %%` block holds a reviewer's verbatim
# words, including their line breaks and alignment, so the whole span is skipped.
COMMENT_DELIM_RE = re.compile(r"%%")

# Inline code spans. A `%%` inside one is prose about comments, not a delimiter.
INLINE_CODE_RE = re.compile(r"`[^`]*`")

# Two trailing spaces are an intentional markdown hard break; keep them.
TRAILING_BREAK_RE = re.compile(r"\S {2,}$")

# A run of spaces between two words, mid-line. Invisible in Obsidian but a
# reliable fingerprint of a paragraph that was joined by hand.
INNER_SPACES_RE = re.compile(r"\S {2,}\S")

MAX_REPORTED_PER_FILE = 12


def advance_fence(line: str, fence: tuple[str, int] | None) -> tuple[tuple[str, int] | None, bool]:
    """Update fenced-block state for one line.

    ``fence`` is ``(marker character, marker length)`` while inside a block, else
    ``None``. A block closes only on a marker of the same character, at least as long,
    with nothing after it, as in CommonMark.

    Returns:
        ``(new_fence, skip_this_line)`` -- ``skip_this_line`` is True for an opening or
        closing line and for every line inside a block.
    """
    m = FENCE_RE.match(line)
    if fence is None:
        if m:
            return (m.group(1)[0], len(m.group(1))), True
        return None, False

    closes = m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not line[m.end():].strip()
    return (None if closes else fence), True


def unclosed_fence_line(lines: list[str]) -> int | None:
    """Index of the line that opens a fenced block still open at end of file, else ``None``.

    Both checks skip everything inside a fence, so a block that never closes (for
    example one opened with four backticks and closed with three) hides the rest of
    the file from them. Report it instead of passing silently.
    """
    fence: tuple[str, int] | None = None
    opened = 0
    for idx in range(_frontmatter_end(lines), len(lines)):
        was_open = fence is not None
        fence, _ = advance_fence(_strip_quote(lines[idx]), fence)
        if fence is not None and not was_open:
            opened = idx

    return opened if fence is not None else None


def _frontmatter_end(lines: list[str]) -> int:
    """Return the index just past a leading YAML frontmatter block, else 0."""
    if not lines or lines[0].strip() != "---":
        return 0

    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return idx + 1

    return 0


def _toggle_comment_state(line: str, in_comment: bool) -> tuple[bool, bool]:
    """Update ``%% ... %%`` comment-span state for one line.

    A span may open and close on one line, or run across many, so the state
    carries from line to line rather than being re-derived per line.

    Returns:
        ``(new_in_comment, skip_this_line)`` -- ``skip_this_line`` is True when
        the line was inside a comment span *before* this line, or carries an
        opening/closing delimiter itself.
    """
    delims = len(COMMENT_DELIM_RE.findall(INLINE_CODE_RE.sub("", line)))
    was_in_comment = in_comment
    if delims % 2 == 1:
        in_comment = not in_comment

    return in_comment, (was_in_comment or bool(delims))


def _is_load_bearing_line(line: str, lines: list[str], idx: int) -> bool:
    """Whether this line's own structure carries meaning (so it isn't wrappable prose).

    Covers indented code, setext headings and their underlines, and the block
    constructs in :data:`STRUCTURAL_RE`. Fenced blocks and ``%% ... %%`` spans
    are excluded by the caller before this is reached.
    """
    if not line.strip() or STRUCTURAL_RE.match(line):
        return True

    if INDENTED_CODE_RE.match(line) or SETEXT_UNDERLINE_RE.match(line):
        return True

    # A line directly above a setext underline is heading text, not prose.
    return bool(idx + 1 < len(lines) and SETEXT_UNDERLINE_RE.match(lines[idx + 1]))


def _prose_line_indexes(lines: list[str]) -> set[int]:
    """Return indexes of lines that are ordinary prose (wrappable body text).

    Everything whose line structure carries meaning is excluded: fenced blocks,
    indented code, setext headings and their underlines, ``%% ... %%`` comment
    spans, and the block constructs in :data:`STRUCTURAL_RE`. Misclassifying any
    of those as prose is what made the old ``--fix`` destructive, and still makes
    a *report* actively misleading (PR 119621 review).
    """
    prose: set[int] = set()
    fence: tuple[str, int] | None = None
    in_comment = False

    for idx in range(_frontmatter_end(lines), len(lines)):
        line = lines[idx]

        fence, skip = advance_fence(line, fence)
        if skip:
            continue

        in_comment, skip = _toggle_comment_state(line, in_comment)
        if skip:
            continue

        if _is_load_bearing_line(line, lines, idx):
            continue

        prose.add(idx)

    return prose


def _wrapped_paragraphs(lines: list[str]) -> list[tuple[int, int]]:
    """Find prose paragraphs spanning 2+ consecutive lines.

    Returns a list of ``(start_index, end_index)`` inclusive line-index pairs,
    each identifying one hard-wrapped paragraph.
    """
    prose = _prose_line_indexes(lines)
    runs: list[tuple[int, int]] = []
    start: int | None = None

    for idx in range(len(lines) + 1):
        if idx in prose and not TRAILING_BREAK_RE.search(lines[idx]):
            start = idx if start is None else start
            continue

        # Run ended. A run of 2+ lines is a hard-wrapped paragraph. Include a
        # trailing break-terminated line so its group is reported as one unit.
        end = idx if idx in prose else idx - 1
        if start is not None and end > start:
            runs.append((start, end))

        start = None

    return runs


def _strip_quote(line: str) -> str:
    """Remove leading blockquote markers so nested constructs are detectable."""
    return re.sub(r"^\s*(?:>\s?)+", "", line)


def _space_check_indexes(lines: list[str]) -> set[int]:
    """Return indexes of lines where a run of spaces is a real defect.

    Deliberately excludes five cases where multiple spaces are load-bearing or
    not ours to touch:

    * fenced blocks (aligned code and Mermaid) -- including fences nested inside
      a blockquote, which is how review logs quote a replaced code block;
    * indented code blocks, whose leading and internal whitespace is syntax;
    * table rows (padded cells);
    * ``%% ... %%`` review comments, whose text is the reviewer's verbatim
      words -- tracked as a span, so interior lines are covered too;
    * blockquotes, because a review log's "Previous text" field quotes the
      superseded wording verbatim and reflowing it would defeat the point.
    """
    eligible: set[int] = set()
    fence: tuple[str, int] | None = None
    in_comment = False

    for idx in range(_frontmatter_end(lines), len(lines)):
        bare = _strip_quote(lines[idx])

        fence, skip = advance_fence(bare, fence)
        if skip:
            continue

        # Same state machine as _prose_line_indexes, run after the fence check
        # so a Mermaid `%% note` inside a fence cannot open a comment span.
        in_comment, skip = _toggle_comment_state(lines[idx], in_comment)
        if skip or bare.lstrip().startswith("|"):
            continue

        if lines[idx].lstrip().startswith(">"):
            continue

        # Indented code's internal alignment is syntax, not a joined paragraph.
        if INDENTED_CODE_RE.match(lines[idx]):
            continue

        eligible.add(idx)

    return eligible


def _space_defect_indexes(lines: list[str]) -> list[int]:
    """Return indexes of eligible lines containing a mid-sentence space run."""
    eligible = _space_check_indexes(lines)
    return [i for i in sorted(eligible) if INNER_SPACES_RE.search(lines[i].strip())]


def table_start_indexes(lines: list[str]) -> list[int]:
    """Indexes of table rows that start a table with no empty line above it.

    Obsidian does not render a table that follows a text line directly, so the
    table shows as raw pipes. Rows inside fences and blockquotes are skipped.
    """
    found: list[int] = []
    fence: tuple[str, int] | None = None

    for idx in range(_frontmatter_end(lines), len(lines)):
        line = lines[idx]
        fence, skip = advance_fence(line, fence)
        if skip or line.lstrip().startswith(">") or not line.lstrip().startswith("|"):
            continue

        above = lines[idx - 1] if idx else ""
        if above.strip() and not above.lstrip().startswith("|") and not FENCE_RE.match(above):
            found.append(idx)

    return found


def _label(path: Path) -> str:
    """Shorten a path for console output, avoiding very long absolute paths."""
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return path.name


def check(path: Path) -> list[str]:
    """Return human-readable findings for one file (empty when clean)."""
    # Undecodable bytes (a cp1252 smart quote) become U+FFFD instead of aborting the run.
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    name = _label(path)
    findings: list[str] = []

    for start, end in _wrapped_paragraphs(lines):
        # Output stays ASCII: these messages are read in consoles that are not
        # reliably UTF-8 (Windows cp1252 mangles smart punctuation).
        preview = lines[start].strip().encode("ascii", "replace").decode("ascii")
        preview = preview[:60] + ("..." if len(preview) > 60 else "")
        findings.append(
            f"{name}:{start + 1}-{end + 1}: hard-wrapped prose "
            f"({end - start + 1} lines) -- {preview}"
        )

    for idx in _space_defect_indexes(lines):
        findings.append(f"{name}:{idx + 1}: run of spaces inside a sentence")

    for idx in table_start_indexes(lines):
        findings.append(f"{name}:{idx + 1}: table with no empty line above it; Obsidian will not render it")

    opened = unclosed_fence_line(lines)
    if opened is not None:
        findings.append(
            f"{name}:{opened + 1}: fenced block is never closed; the rest of the file was not "
            "checked (a closing marker must be the same character and at least as long as the opening one)"
        )

    return findings


def _report_missing(paths: list[Path]) -> bool:
    """Print an error for each non-file path. Returns True if any were missing."""
    missing = [p for p in paths if not p.is_file()]
    for path in missing:
        print(f"[ERROR] no such file: {path}", file=sys.stderr)

    return bool(missing)


def _report_findings(path: Path) -> int:
    """Print one file's findings (capped) and return the total count."""
    findings = check(path)
    for line in findings[:MAX_REPORTED_PER_FILE]:
        print(line)

    extra = len(findings) - MAX_REPORTED_PER_FILE
    if extra > 0:
        print(f"{_label(path)}: ... and {extra} more finding(s)")

    return len(findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="Markdown files to check")
    args = parser.parse_args(argv)

    if _report_missing(args.paths):
        return 2

    total = sum(_report_findings(path) for path in args.paths)
    if total:
        print(f"\n[ERROR] {total} finding(s); fix them by hand -- see the rules above.")
        return 1

    print("[OK] Formatting OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
