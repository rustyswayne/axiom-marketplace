# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""PR gate: skills name each other by namespaced name, and Markdown links resolve.

Two checks over the Markdown the marketplace ships (and the root docs):

**Cross-references** (skills, agents, and commands only). A team skill is invoked by
its namespaced name, ``axiom-design:design-docs``, so another skill's text must
not name it bare. Flagged, outside fenced blocks:

* a team skill's bare name as a whole inline-code span (`` `design-docs` ``) or as a
  slash command (``/design-docs``), in any file other than that skill's own folder;
* a repo path such as ``.claude/skills/...``, which does not exist where the plugin
  is installed. ``~/.claude/skills/`` (a person's own skills folder) is fine.

**Links.** A relative Markdown link ``[text](path)`` must point at a file that exists,
and a link inside a plugin must stay inside that plugin's folder, because a plugin
cannot reach files outside its own root. External URLs and ``#anchor`` links are not
checked. Wikilinks (``[[note]]``) are vault syntax and are not checked.

    uv run scripts/check_skill_refs.py

Exit codes: 0 = clean, 1 = findings.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Callable
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGINS = REPO_ROOT / "plugins"
ROOT_DOCS = ("README.md", "CONTRIBUTING.md", "CHANGELOG.md", "CLAUDE.md")

# One definition of what counts as a fenced block: the plugin's formatting checker.
sys.path.insert(0, str(PLUGINS / "axiom-design" / "scripts"))
from check_md_format import advance_fence  # noqa: E402

CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
REPO_SKILLS_PATH_RE = re.compile(r"(?<![~/\w])\.claude/skills/")


def team_skills(plugins_dir: Path) -> dict[str, set[str]]:
    """Skill name -> the plugins that ship it, for every ``plugins/{plugin}/skills/{skill}/SKILL.md``.

    A set, because two plugins may ship a skill with the same name; the message then
    names both namespaces instead of guessing one.
    """
    skills: dict[str, set[str]] = {}
    for skill in sorted(plugins_dir.glob("*/skills/*/SKILL.md")):
        skills.setdefault(skill.parent.name, set()).add(skill.parent.parent.parent.name)
    return skills


def prose_lines(text: str) -> list[tuple[int, str]]:
    """``(line number, line)`` for lines outside fenced blocks, as CommonMark closes them."""
    out: list[tuple[int, str]] = []
    fence: tuple[str, int] | None = None
    for n, line in enumerate(text.split("\n"), start=1):
        fence, skip = advance_fence(line, fence)
        if not skip:
            out.append((n, line))
    return out


def link_targets(line: str) -> list[str]:
    """Targets of the inline links ``[text](target)`` on one line.

    A target is ``<...>`` (which may hold spaces) or text with balanced parentheses and
    no spaces, so ``[a](foo(1).md)`` has the target ``foo(1).md``. A quoted title may
    follow it. Text that only looks like a link, such as ``[a](two words)``, is not one.
    """
    out: list[str] = []
    pos = line.find("](")
    while pos >= 0:
        start = pos + 2
        while start < len(line) and line[start] in " \t":
            start += 1

        target: str | None
        if line.startswith("<", start):
            close = line.find(">", start)
            target = line[start + 1:close] if close >= 0 else None
            end = close + 1 if close >= 0 else start
        else:
            depth, end = 0, start
            while end < len(line):
                c = line[end]
                if c == "\\":
                    end += 2
                    continue
                if c in " \t" or (c == ")" and depth == 0):
                    break
                depth += (c == "(") - (c == ")")
                end += 1
            target = line[start:end]

        rest = line[end:].lstrip()
        if target and rest[:1] in ('"', "'"):  # an optional title, then the closing paren
            close = rest.find(rest[0], 1)
            rest = rest[close + 1:].lstrip() if close > 0 else ""

        if target and rest.startswith(")"):
            out.append(target)
        pos = line.find("](", max(end, pos + 2))
    return out


def cross_ref_problems(text: str, skills: dict[str, set[str]], own_skill: str | None) -> list[tuple[int, str]]:
    """``(line, message)`` for bare skill names and repo skill paths in ``text``."""
    found: list[tuple[int, str]] = []
    for n, line in prose_lines(text):
        spans = set(CODE_SPAN_RE.findall(line))
        outside_code = CODE_SPAN_RE.sub("", line)
        for name, plugins in skills.items():
            if name == own_skill:
                continue
            slash = re.search(rf"(?<![\w:./-])/{re.escape(name)}(?![\w/-])", outside_code)
            if name in spans or slash:
                options = " or ".join(f"'{p}:{name}'" for p in sorted(plugins))
                found.append((n, f"names skill '{name}' without its plugin; write {options}"))

        if REPO_SKILLS_PATH_RE.search(line):
            found.append((n, "repo path '.claude/skills/...' does not exist in an installed plugin; "
                             "name the skill as 'plugin:skill' or use a path relative to the skill's folder"))
    return found


def link_problems(
    text: str,
    file: Path,
    plugin_root: Path | None,
    exists: Callable[[Path], bool],
) -> list[tuple[int, str]]:
    """``(line, message)`` for relative links that dangle or leave the plugin."""
    found: list[tuple[int, str]] = []
    for n, line in prose_lines(text):
        for target in link_targets(CODE_SPAN_RE.sub("", line)):
            if re.match(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|#|/)", target):
                continue  # URL, mailto:, in-page anchor, or an absolute path

            rel = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not rel:
                continue

            resolved = Path(*file.parent.parts, *rel.split("/"))
            normal = Path(_normalize(resolved))
            if plugin_root is not None and not _inside(normal, plugin_root):
                found.append((n, f"link '{target}' leaves the plugin folder; a plugin cannot reach outside its root"))
            elif not exists(normal):
                found.append((n, f"link '{target}' does not exist"))
    return found


def _normalize(path: Path) -> str:
    parts: list[str] = []
    for part in path.parts:
        if part == "..":
            if parts and parts[-1] not in ("..",) and not parts[-1].endswith((":", "\\", "/")):
                parts.pop()
            else:
                parts.append(part)
        elif part != ".":
            parts.append(part)
    return str(Path(*parts)) if parts else "."


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def scanned_files(repo_root: Path) -> list[Path]:
    """Markdown the marketplace ships or documents, minus eval fixtures and templates."""
    files = [repo_root / name for name in ROOT_DOCS if (repo_root / name).is_file()]
    for path in sorted((repo_root / "plugins").rglob("*.md")):
        rel = path.relative_to(repo_root).as_posix()
        if "/evals/" in rel or "/assets/templates/" in rel or "/node_modules/" in rel:
            continue
        files.append(path)
    return files


def main() -> int:
    skills = team_skills(PLUGINS)
    count = 0

    for path in scanned_files(REPO_ROOT):
        rel = path.relative_to(REPO_ROOT)
        parts = rel.parts
        plugin_root = REPO_ROOT / "plugins" / parts[1] if parts[0] == "plugins" else None
        in_skill_tree = plugin_root is not None and len(parts) > 2 and parts[2] in ("skills", "agents", "commands")
        own_skill = parts[3] if in_skill_tree and parts[2] == "skills" and len(parts) > 3 else None

        text = path.read_text(encoding="utf-8", errors="replace")
        problems = link_problems(text, path, plugin_root, Path.exists)
        if in_skill_tree:
            problems += cross_ref_problems(text, skills, own_skill)

        for line, message in sorted(problems):
            print(f"{rel.as_posix()}:{line}: {message}")
            count += 1

    if count:
        print(f"\n{count} problem(s). See CONTRIBUTING.md, 'Conventions'.")
        return 1

    print("[OK] cross-references are namespaced and links resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
