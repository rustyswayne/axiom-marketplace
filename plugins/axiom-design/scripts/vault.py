# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""vault.py: index, impact, lint, stale, and brief for a v2 design vault, plus init, update, and migrate.

Standard library only. Usage (quote paths with spaces):

  uv run vault.py <vault> index  [--type T[,T]] [--status S[,S]] [--tag TAG] [--project NAME] [--all] [--tasks]
  uv run vault.py <vault> impact <note> [--depth N]
  uv run vault.py <vault> work   [<design or epic>] [--project NAME]
  uv run vault.py <vault> tasks  <change>
  uv run vault.py <vault> close  <change> [--check | --release [--today YYYY-MM-DD]] | close --pending
  uv run vault.py <vault> repo   [<change>] [--origin URL]
  uv run vault.py <vault> commit-check [<change>] [--base REF | --hook status|install|decline|remove]
  uv run vault.py <vault> comments <note> [--json]
  uv run vault.py <vault> gate   <note> --to <status> [--json]
  uv run vault.py <vault> brief  [--type T[,T]] [--tag TAG] [--note N[,N]] [--level 0|1] [--all]
  uv run vault.py <vault> lint
  uv run vault.py <vault> stale  [--today YYYY-MM-DD]
  uv run vault.py <vault> lexcheck <file>
  uv run vault.py <vault> stats
  uv run vault.py <vault> schema
  uv run vault.py <vault> init   [--project NAME] [--repo URL] [--areas a,b]
  uv run vault.py <vault> update [--dry-run]
  uv run vault.py <vault> add-project --name NAME --repo URL [--charter NOTE] [--repo-name NAME] [--dry-run]
  uv run vault.py <vault> add-repo --project NAME --repo URL [--repo-name NAME] [--dry-run]
  uv run vault.py <vault> migrate [--dry-run]

Why: Claude reads the one-line index or the impact list (cheap) and then opens only the
notes that matter (expensive). ``index`` shows active notes only, unless ``--all`` or
``--status`` is given. ``schema`` prints the note types, folders, statuses, and word budgets
that this script enforces, read from ``_meta/schema.json``. ``_meta/schema.md`` explains them.
``stale`` lists notes whose status looks wrong, each with its reason and age, and changes nothing.
``migrate`` brings each open note made from an older template up to its template's current shape,
and stamps it with that template's schema version (ADR-018). A finished note keeps its stamp, and
each lint rule applies only from the version that added it (ADR-020). Run it with ``--dry-run`` first.

``add-project`` and ``add-repo`` write the project list in ``_meta/vault.json`` and change no note.

``init`` and ``update`` copy the plugin's managed files (schema, templates, this script,
the universal lexicon, the views in 90-views/) into the vault and add any missing seed file
(home note, vault README). They need the plugin's ``assets/vault`` folder, so run them from the plugin
copy of this script, not from the copy inside a vault.

``repo`` names the repo and the project of the working folder, from its ``origin``. Given a change, it also
checks that the change is built there. It runs the same from the copy inside a vault.

``commit-check`` compares the working folder's branch with the task notes of its change. Alone, it says what the
newest commit leaves to write. With ``--base`` it lists each commit since there that no task names; name the change, so nothing is guessed. Neither writes anything. ``--hook install`` adds a
git ``post-commit`` hook to the working folder's clone, so git runs the check after each commit, in every harness.
The hook runs a copy of this script in the clone's ``.git`` folder, so no branch can change what runs.

``comments`` lists a note's open review comments and the answers a person has not checked, and says where an answer
is recorded. ``gate`` lists the checks before a status change: the script makes the ones it can, and prints the rest
as questions. Both write nothing.

Exit codes: 0 = ok, 1 = lint errors, or a check in ``gate`` that failed, 2 = bad arguments or the command could not run,
3 = ``repo`` found no match in the settings, 4 = the change belongs to another repo.

This file holds classes and functions together on purpose. It is copied into every vault
as one script (``_meta/scripts/vault.py``), so it cannot be split into modules.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from urllib.parse import unquote

# ---- schema (read from _meta/schema.json; _meta/schema.md is the page a person reads) ----
SCHEMA_FILE = "schema.json"


class SchemaError(Exception):
    """The schema file is missing or cannot be used."""


def schema_path() -> Path:
    """The schema file that ships beside this script.

    In a vault the script is ``_meta/scripts/vault.py`` and the schema is ``_meta/schema.json``.
    In the plugin the script is ``scripts/vault.py`` and the schema is in the vault kit.
    The script and its schema are one pair: it never reads the schema of the vault it checks.
    """
    here = Path(__file__).resolve().parent
    in_vault = here.parent / SCHEMA_FILE
    in_plugin = here.parent / "assets" / "vault" / "managed" / "_meta" / SCHEMA_FILE
    return in_vault if in_vault.is_file() else in_plugin


def load_schema(path: Path | None = None) -> dict:
    path = path or schema_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SchemaError(
            f"the schema file {path} was not found. In a vault, run vault-update to restore _meta/{SCHEMA_FILE}."
        ) from exc
    except json.JSONDecodeError as exc:
        raise SchemaError(f"the schema file {path} is not valid JSON ({exc}). In a vault, run vault-update.") from exc
    missing = [key for key in ("schemaVersion", "statuses", "types") if not (isinstance(data, dict) and data.get(key))]
    if missing:
        raise SchemaError(f"the schema file {path} has no {', '.join(missing)}. In a vault, run vault-update.")
    return data


# A script that imports this module gets SchemaError, like any other error. Only this file run
# as the program turns it into a message and an exit code, because it is the copy in every vault.
try:
    SCHEMA = load_schema()
except SchemaError as exc:
    if __name__ != "__main__":
        raise
    print(f"error: {exc}", file=sys.stderr)
    sys.exit(2)

SCHEMA_VERSION = str(SCHEMA["schemaVersion"])
TYPE_FOLDER = {name: spec["folder"] for name, spec in SCHEMA["types"].items()}
FOLDERS = sorted(set(TYPE_FOLDER.values())) + list(SCHEMA.get("extraFolders", []))
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TYPE_STATUSES = {name: list(spec.get("statuses") or SCHEMA["statuses"]) for name, spec in SCHEMA["types"].items()}
STATUSES = set(SCHEMA["statuses"]).union(*TYPE_STATUSES.values())  # every status of every type
HUB_TYPES = {name for name, spec in SCHEMA["types"].items() if spec.get("hub")}  # a folder per note, with its parts
FOLLOWS_PARENT = {name for name, spec in SCHEMA["types"].items() if spec.get("follows") == "parent"}
TYPE_REQUIRED = {name: set(spec.get("required", [])) for name, spec in SCHEMA["types"].items()}
REQUIRED_WHEN_OPEN = {name: spec["requiredWhenOpen"] for name, spec in SCHEMA["types"].items() if spec.get("requiredWhenOpen")}
ALLOWED_VALUES = {name: spec["values"] for name, spec in SCHEMA["types"].items() if spec.get("values")}
TEMPLATE_VERSION = {name: spec["templateVersion"] for name, spec in SCHEMA["types"].items() if spec.get("templateVersion")}
INACTIVE = set(SCHEMA.get("inactiveStatuses", []))  # no longer true: impact and briefs skip these
CLOSED = set(SCHEMA.get("closedStatuses", []))  # finished or gone: the default index hides these
GATE_OPEN = set(SCHEMA.get("gateOpenStatuses", []))  # a person has agreed: the next step may start
REPLACED = set(SCHEMA.get("replacedStatuses", []))  # inactive because another note took its place
FINISHED = CLOSED - INACTIVE  # closed and still true: the work shipped
UNAGREED = STATUSES - GATE_OPEN - CLOSED  # written, not yet agreed
DESIGN_STATUSES = set(TYPE_STATUSES.get("design", SCHEMA["statuses"]))
SHIPPED = min(FINISHED & DESIGN_STATUSES, default="")  # the status a design takes when its work shipped
GIVEN_UP = min((INACTIVE - REPLACED) & DESIGN_STATUSES, default="")  # the status a design takes when its work was given up
WORD_BUDGET = {name: spec["wordBudget"] for name, spec in SCHEMA["types"].items() if spec.get("wordBudget")}  # body words
SUMMARY_MAX_WORDS = int(SCHEMA.get("summaryMaxWords", 30))
TASK_SPEC = SCHEMA["types"].get("task", {})
TASK_DOING = str(TASK_SPEC.get("inProgress", ""))  # the status of a task in hand
TASK_ORIGINS = list(TASK_SPEC.get("origins", []))
PLANNED_ORIGIN = TASK_ORIGINS[0] if TASK_ORIGINS else ""  # present when the change became ready; the others were added
TASK_DONE = FINISHED & set(TYPE_STATUSES.get("task", []))  # a task in this status names its commit
TASK_NEEDS_SINCE = str(TASK_SPEC.get("needsSince", "0"))  # a change stamped from this version names each task's needs (ADR-027); an older one runs in order
TASK_WAITING = next(iter(TYPE_STATUSES.get("task", [])), "")  # the first status of a task: not started
CHANGE_CLOSED = FINISHED & set(TYPE_STATUSES.get("change", []))  # set only by the close
# The work statuses an epic takes, in the schema's order: proposed, ready, in progress, closed, dropped (ADR-026).
EPIC_PROPOSED, EPIC_READY, EPIC_STARTED, EPIC_CLOSED, EPIC_DROPPED = (TYPE_STATUSES.get("epic", []) + [""] * 5)[:5]
CHANGE_READY, CHANGE_STARTED = (TYPE_STATUSES.get("change", []) + [""] * 3)[1:3]  # agreed, and a branch exists
RULES = dict(SCHEMA.get("rules", {}))  # rule id -> level and since (ADR-020)
UNSTAMPED_VERSION = str(SCHEMA.get("unstampedVersion", "0"))  # how a note with no stamp is judged
TYPE_SINCE = {name: spec["since"] for name, spec in SCHEMA["types"].items() if spec.get("since")}  # the version that added the type
# Relationship properties. "Strong" edges carry impact; "related" does not.
IMPACT_REVERSE = tuple(SCHEMA.get("impactRelations", []))
RELATIONS = tuple(SCHEMA.get("relations", []))
NO_SUMMARY_TYPES = {name for name, spec in SCHEMA["types"].items() if "summary" not in spec.get("required", [])}
VIEWS_FOLDER = "90-views"
SKIP_PARTS = {".obsidian", ".git", ".trash", "_meta", VIEWS_FOLDER}

WIKI = re.compile(r"\[\[([^\]|#]+?)(?:#[^\]|]*?)?(?:\\?\|[^\]]*)?\]\]")  # "\|" is Obsidian's pipe inside a table; a stray "\" stays in the name
FENCE_OPEN = re.compile(r"(?P<lead>[ \t]*(?P<quote>>)?[ \t>]*(?P<item>(?:[-*+]|\d+[.)])[ \t]+)?)(?P<mark>`{3,}(?=[^`]*$)|~{3,})")
FENCE_CLOSE = re.compile(r"[ \t>]*(`{3,}|~{3,})\s*")
INLINE_CODE = re.compile(r"(?<![\\`])(`+)(?!`)[^\n]*?(?<!`)\1(?!`)")  # closed by as many backticks as opened it, on the same line
DATED_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}")
STATUS_LINE = re.compile(r"^\*\*Status:\*\*", re.M)
REVIEW_COMMENT = re.compile(r"%%.*?%%", re.S)  # a reviewer's comment, or the marker of an answer
ANSWER_MARKER = re.compile(r"%%\s*ANSWERED\b")  # its comment is answered; a person has not checked the answer yet
COMMENT_KINDS = ("QUESTION", "REVIEW", "CODE", "PROMPT")  # a comment with no kind, or an old one, is a REVIEW
HISTORY = re.compile(r"^## History[ \t]*\n.*?(?=^## |\Z)", re.S | re.M)  # one row per answered comment
NO_COMMENT_TYPES = {"log", "inbox"}  # a log row quotes a comment; an inbox note keeps raw words

# ---- managed and seeded files (ADR-003) --------------------------------------
# Managed files are overwritten on every update. Seed files are written once, then the
# project owns them. A seed file whose name would be picked up by tools inside the plugin
# (CLAUDE.md, a dot-folder) is stored under another name.
SEED_TARGETS = {
    "vault-claude.md": "CLAUDE.md",
    "vault-readme.md": "README.md",
    "obsidian/templates.json": ".obsidian/templates.json",
    "vault.json": "_meta/vault.json",
}
VAULT_JSON = "_meta/vault.json"
SCRIPT_TARGET = "_meta/scripts/vault.py"
PLUGIN_NAME = "axiom-design"


# ---- parsing ----------------------------------------------------------------
def strip_comment(val: str) -> str:
    """Drop a YAML comment (`` # ...`` outside quotes) from the end of a value."""
    quote = ""
    for i, ch in enumerate(val):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].rstrip()
    return val


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    raw, body = text[3:end], text[end + 4:].lstrip("\n")
    fm: dict = {}
    key = None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), strip_comment(m.group(2).strip())
            if val == "":
                fm[key] = []
            elif val.startswith("[") and val.endswith("]") and not val.startswith("[["):
                fm[key] = [v.strip().strip("\"'") for v in val[1:-1].split(",") if v.strip()]
            else:
                if val[0] not in "\"'" and (": " in val or val.endswith(":") or val[0] in "{&*!|>%@`"):
                    fm.setdefault("_yaml_errors", []).append(f"{key}: unquoted value needs quotes")
                fm[key] = val.strip("\"'")
        elif key and re.match(r"^\s+-\s*", line):
            item = strip_comment(re.sub(r"^\s+-\s*", "", line).strip()).strip("\"'")
            cur = fm.get(key)
            if not isinstance(cur, list):
                cur = [cur] if cur else []
            cur.append(item)
            fm[key] = cur
    return fm, body


def fence_end(lines: list[str], at: int, m: re.Match) -> int:
    """The line after the fenced block that opens at ``lines[at]``; ``at`` when it is no block."""
    mark, quoted, item = m["mark"], bool(m["quote"]), bool(m["item"])
    deep = len(m["lead"]) > 3  # four spaces make a block of text, unless a list item holds the fence
    for i in range(at + 1, len(lines)):
        line = lines[i]
        indent = len(line) - len(line.lstrip(" \t"))
        if quoted and not line.lstrip(" \t").startswith(">"):
            return i  # the quote ended, and its fence with it
        if not quoted and line.strip() and item and indent < len(m["lead"].expandtabs(1)):
            return i  # so did the list item
        if not quoted and line.strip() and deep and not indent:
            return at
        closes = FENCE_CLOSE.fullmatch(line)
        if closes and closes[1][0] == mark[0] and len(closes[1]) >= len(mark) and (">" in line) == quoted:
            return i + 1
    return at if deep and not quoted and not item else len(lines)


def without_fences(body: str, keep_place: bool = False) -> str:
    """``body`` without its fenced blocks, read as Obsidian reads them. With ``keep_place``, spaces stand in for them."""
    lines, out, i = body.split("\n"), [], 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        end = fence_end(lines, i, m) if m else i
        if end == i:
            out.append(lines[i])
            i += 1
            continue
        out += [" " * len(line) if keep_place else "" for line in lines[i:end]]
        i = end
    return "\n".join(out)


def without_code(body: str, keep_place: bool = False) -> str:
    """``body`` without its fenced blocks and its code spans. Each line keeps its number."""
    return INLINE_CODE.sub(lambda m: " " * len(m[0]) if keep_place else "", without_fences(body, keep_place))


def as_list(v: object) -> list[str]:
    if v is None or v == "":
        return []
    return v if isinstance(v, list) else [v]


def link_targets(values: object) -> list[str]:
    out = []
    for v in as_list(values):
        out += [t.strip() for t in WIKI.findall(v)] or ([v.strip()] if v.strip() else [])
    return out


def word_pattern(word: str) -> re.Pattern:
    """Match ``word`` as a whole word, also when it starts or ends with a symbol such as ``)``."""
    return re.compile(rf"(?<!\w){re.escape(word)}(?!\w)", re.I)


class Note:
    def __init__(self, root: Path, path: Path) -> None:
        self.path = path
        self.rel = path.relative_to(root).as_posix()
        self.name = path.stem
        text = path.read_text(encoding="utf-8-sig", errors="replace")  # -sig: a BOM must not hide the properties
        self.fm, self.body = parse_frontmatter(text)
        self.chars = len(text)
        self.type = str(self.fm.get("type", ""))
        self.status = str(self.fm.get("status", ""))
        self.summary = str(self.fm.get("summary", "")).strip()
        self.tags = as_list(self.fm.get("tags"))
        self.aliases = as_list(self.fm.get("aliases"))
        self.schema = " ".join(as_list(self.fm.get("schema"))).strip()  # the template version it was made from
        prose = without_code(self.body)
        self.prose = prose
        self.words = len(HISTORY.sub("", prose).split())  # a note is not longer because its comments were answered
        self.body_links = [t.strip() for t in WIKI.findall(prose)]  # links inside code are examples
        self.rels = {r: link_targets(self.fm.get(r)) for r in RELATIONS}

    def tldr(self) -> list[str]:
        m = re.search(r"^## TL;DR\s*\n(.*?)(?=^## |\Z)", self.body, re.S | re.M)
        if not m:
            return []
        return [ln.strip() for ln in m.group(1).splitlines() if ln.strip().startswith(("-", "*", "1"))]


class Vault:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.notes: list[Note] = []
        for p in sorted(root.rglob("*.md")):
            parts = p.relative_to(root).parts
            if SKIP_PARTS & set(parts) or len(parts) == 1 or not p.is_file():  # root files (README, CLAUDE, home) are exempt; a folder can end in .md too
                continue
            self.notes.append(Note(root, p))
        self.by_key: dict[str, Note] = {}
        self.dupes: list[str] = []
        for n in self.notes:
            k = n.name.lower()
            if k in self.by_key:
                self.dupes.append(n.name)
            self.by_key[k] = n
        for n in self.notes:
            for a in n.aliases:
                self.by_key.setdefault(a.lower(), n)

    def resolve(self, target: str) -> Note | None:
        t = target.split("/")[-1].removesuffix(".md").lower()
        return self.by_key.get(t)

    def config(self) -> dict:
        """``_meta/vault.json`` as a dict, or ``{}`` when it is missing or unreadable."""
        return read_vault_json(self.root)

    @cached_property
    def projects(self) -> list[Project]:
        """The projects of this vault: at least one."""
        return read_projects(self.config())

    def covers(self, n: Note, project: Project) -> bool:
        """Whether ``n`` is of use to ``project``. A note that names no project is of use to each one.

        A task, a part, and a release note follow their parent, an epic its changes, and a charter the project that names it.
        """
        parent = next((p for p in (self.resolve(t) for t in n.rels["parent"]) if p is not None and p is not n), None)
        if n.type == "change":
            owner = self.project_of(n)
            return owner is None or owner is project  # one with no known repo is shown, because lint asks for its repo
        if n.type == "epic":
            changes = [c for c in self.notes if c.type == "change" and n in [self.resolve(t) for t in c.rels["epic"]]]
            return not changes or any(self.covers(c, project) for c in changes)
        if n.type in {"task", "release"} and parent is not None and parent.type == "change":
            return self.covers(parent, project)
        if n.type == "part" and parent is not None and parent.type == "design":
            n = parent
        named = as_list(n.fm.get("projects"))
        owners = [p for p in self.projects if self.resolve(p.charter) is n]
        return (not named or project.name in named) and (not owners or project in owners)

    def project_named(self, name: str) -> Project | None:
        """The project called ``name``; says which there are when there is none."""
        found = next((p for p in self.projects if p.name == name), None)
        if found is None:
            print(f"no project is named '{name}'. This vault has {', '.join(p.name for p in self.projects if p.name) or 'none'}.", file=sys.stderr)
        return found

    def project_of(self, change: Note) -> Project | None:
        """The project that owns the change's ``repo``; the only one when the change names no repo, else ``None``."""
        name = " ".join(as_list(change.fm.get("repo"))).strip()
        if len(self.projects) == 1 and (not name or not self.projects[0].listed):
            return self.projects[0]
        address = repo_address(self.repos.get(name, ""))
        owners = [p for p in self.projects if name in p.repos or (address and address in map(repo_address, p.repos.values()))]
        return owners[0] if len(owners) == 1 else None  # two owners is a settings error: neither one's opt-in counts

    @cached_property
    def repos(self) -> dict[str, str]:
        """Repo name -> its address, for every project."""
        return {name: url for p in self.projects for name, url in p.repos.items()}


# ---- projects (schema section 9) ------------------------------------------------
PROJECT_KEYS = ("repo", "ado", "allowSelfApproval")  # they move from the top of vault.json into each entry of the list
PROJECTS_SINCE = "2.14.0"  # the schema version that added the project list
PROJECT_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass
class Project:
    """One project of a vault, from its entry in ``projects`` or from the keys of a vault with no list."""

    name: str
    charter: str
    repos: dict[str, str] = field(default_factory=dict)  # repo name -> its address
    self_approval: bool = False
    listed: bool = True  # False: built from the old keys
    faults: list[str] = field(default_factory=list)


def repo_name(url: str) -> str:
    """The name of the repo at ``url``: the last part of its path, without ``.git``."""
    return re.split(r"[/:]", url.strip().rstrip("/"))[-1].removesuffix(".git")


WEB_ADDRESS = re.compile(r"(?:[a-z]+://)?(?:[^/@]+@)?([\w-]+(?:\.[\w-]+)+)(?::\d+(?=/))?[:/]+([^?#]+)")
PULL_REQUEST_PATH = re.compile(r"/(?:pull|pullrequest|-/merge_requests)/\d+.*$")


def repo_address(url: str) -> str:
    """The repo that ``url`` is in, written one way for HTTPS, SSH, and a pull request; ``""`` when it is no address.

    GitHub has a second SSH host, and Azure DevOps several forms of one address: ``dev.azure.com``, ``{org}.visualstudio.com``, and an SSH host for each.
    """
    m = WEB_ADDRESS.match(unquote(url.strip()).casefold())
    if not m:
        return ""
    host, path = m.group(1).removeprefix("www."), PULL_REQUEST_PATH.sub("", m.group(2)).strip("/").removesuffix(".git")
    parts = path.split("/")
    if host in {"github.com", "ssh.github.com"}:  # the second is SSH over port 443
        return "/".join(["github.com", *parts[:2]]) if len(parts) > 1 else ""
    if host in {"ssh.dev.azure.com", "vs-ssh.visualstudio.com"}:
        return "/".join(["dev.azure.com", *parts[1:4]]) if len(parts) > 3 else ""  # v3/{org}/{project}/{repo}
    if host.endswith(".visualstudio.com"):
        parts = [host.split(".")[0], *(p for p in parts if p != "defaultcollection")]
        host = "dev.azure.com"
    if host == "dev.azure.com":
        at = parts.index("_git") if "_git" in parts else 0
        repo = parts[at + 1:at + 2]
        if not at or not repo:
            return ""
        parts = parts[:at] + (repo if at > 1 else repo * 2)  # with no project in the address, it has the repo's name
    return "/".join([host, *parts])


SIGN_IN = re.compile(r"(https?://)[^/\s\"]*@", re.I)
SSH_PASSWORD = re.compile(r"(ssh://[^/\s\":@]+):[^/\s\"]*@", re.I)
SSH_HOST = re.compile(r"(?:ssh://(?:[^/@\s]+@)?|(?:[^/@:\s]+@))(\w[\w.-]*)(?=[:/])|(\w[\w.-]+)(?=:[^/\\])", re.I)


def without_sign_in(text: str) -> str:
    """``text`` with no name, password, or token in the addresses it holds. The ``git`` user of an SSH address stays."""
    text = SSH_PASSWORD.sub(r"\1@", SIGN_IN.sub(r"\1", text))
    return re.sub(r"^[^/\s@:]+:[^/\s]*@", "", text)  # an address with no scheme


def program(name: str) -> str:
    """The full path of a program, from ``PATH``. Windows would look in the working folder first, and a branch can put a ``git.exe`` there."""
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        found = shutil.which(os.path.join(folder, name)) if os.path.isabs(folder) else None
        if found:
            return found
    raise FileNotFoundError(name)


def ssh_host(host: str) -> str:
    """The real name of an SSH host, from the person's own SSH settings: ``github.com-work`` can be ``github.com``. It connects to nothing."""
    try:
        done = subprocess.run([program("ssh"), "-G", host], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return host
    found = re.search(r"^hostname (\S+)$", done.stdout, re.M)
    return found[1] if done.returncode == 0 and found else host


def with_real_host(url: str) -> str:
    """An SSH address with its host alias replaced; any other address as it is."""
    m = SSH_HOST.match(url)
    if not m:
        return url
    at = 1 if m[1] else 2
    real = url[: m.start(at)] + ssh_host(m[at]) + url[m.end(at):]
    # GitHub over port 443 has a second host name, and is the same address either way: keep what was given.
    return real if repo_address(real) != repo_address(url) else url


def has_project_list(config: dict) -> bool:
    return "projects" in config


def read_projects(config: dict) -> list[Project]:
    """The ``projects`` list, or one project built from the old keys when there is no list."""
    if not has_project_list(config):
        url = str(config.get("repo") or "")
        repos = {repo_name(url): url} if repo_name(url) else {}
        return [Project(str(config.get("project") or ""), "charter", repos, config.get("allowSelfApproval") is True, listed=False)]
    entries = config["projects"] if isinstance(config["projects"], list) else []
    return [read_project(entry, i) for i, entry in enumerate(entries, 1)]


def read_project(entry: object, place: int) -> Project:
    """One entry of the list, with what is wrong in its shape."""
    if not isinstance(entry, dict):
        return Project("", "", faults=[f"entry {place} is not an object"])
    name = str(entry.get("name") or "")
    found = Project(name, str(entry.get("charter") or ""), self_approval=entry.get("allowSelfApproval") is True)
    if not PROJECT_NAME.fullmatch(name):
        found.faults.append(f"entry {place} has the name '{name}'; use lowercase words joined with hyphens" if name else f"entry {place} has no name")
    repos = entry.get("repos") or []
    for repo in repos if isinstance(repos, list) else [repos]:
        label = str(repo.get("name") or "") if isinstance(repo, dict) else ""
        if not label:
            found.faults.append(f"project '{name}' has a repo with no name")
        elif label in found.repos:
            found.faults.append(f"project '{name}' lists the repo '{label}' twice")
        else:
            url = found.repos[label] = str(repo.get("url") or "").strip()
            if not repo_address(url):  # lint could not tell whether a pull request is in it
                found.faults.append(f"repo '{label}' has " + (f"'{without_sign_in(url)}', which is not the address of a repo" if url else "no address; add its 'url'"))
    return found


def list_faults(projects: list[Project]) -> list[str]:
    """What is wrong in a project list, on its own and between its entries. Charters are checked apart, against the notes."""
    if not projects:
        return ["'projects' names no project; list at least one, or remove it"]
    faults: list[str] = []
    seen: set[str] = set()
    owner: dict[str, str] = {}
    label: dict[str, str] = {}  # address -> the first name it was listed under
    for p in projects:
        faults += p.faults
        if p.name and p.name in seen:
            faults.append(f"two projects are named '{p.name}'")
        seen.add(p.name)
        for repo in p.repos:
            if repo in owner:
                faults.append(f"projects '{owner[repo]}' and '{p.name}' both list the repo '{repo}'; a repo belongs to one project")
            owner.setdefault(repo, p.name)
            address = repo_address(p.repos[repo])
            if address and label.setdefault(address, repo) != repo:
                faults.append(f"'{repo}' and '{label[address]}' are the same repo, {address}; list it once, in one project")
    return faults


# ---- managed files ------------------------------------------------------------
def read_vault_json(root: Path) -> dict:
    try:
        data = json.loads((root / VAULT_JSON).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def file_hash(data: bytes) -> str:
    """A short content hash that ignores line-ending differences (OneDrive, git, editors)."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()[:16]


def default_assets() -> Path | None:
    """The plugin's ``assets/vault`` folder, when this script runs from the plugin."""
    folder = Path(__file__).resolve().parent.parent / "assets" / "vault"
    return folder if (folder / "managed").is_dir() else None


def plugin_version() -> str:
    try:
        manifest = Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json"
        return str(json.loads(manifest.read_text(encoding="utf-8")).get("version", "unknown"))
    except (OSError, json.JSONDecodeError):
        return "unknown"


def managed_sources(assets: Path) -> dict[str, bytes]:
    """Vault-relative path -> content, for every managed file (this script included)."""
    base = assets / "managed"
    out = {p.relative_to(base).as_posix(): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}
    out[SCRIPT_TARGET] = Path(__file__).resolve().read_bytes()
    return out


def seed_sources(assets: Path) -> dict[str, bytes]:
    """Vault-relative path -> content, for every seed file."""
    base = assets / "seed"
    out = {}
    for p in sorted(base.rglob("*")):
        if p.is_file():
            rel = p.relative_to(base).as_posix()
            out[SEED_TARGETS.get(rel, rel)] = p.read_bytes()
    return out


def write_file(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.replace(b"\r\n", b"\n"))


def managed_block(managed: dict[str, bytes]) -> dict:
    return {
        "plugin": PLUGIN_NAME,
        "version": plugin_version(),
        "files": {rel: file_hash(data) for rel, data in sorted(managed.items())},
    }


def save_vault_json(root: Path, config: dict) -> None:
    write_file(root / VAULT_JSON, (json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def version_tuple(text: object) -> tuple[int, ...]:
    """``(2, 1, 0)`` for ``"2.1.0"``; ``()`` when the text is not a dotted number."""
    try:
        return tuple(int(part) for part in str(text).strip().split("."))
    except ValueError:
        return ()


def newer_than_plugin(config: dict) -> str | None:
    """Why this copy of the plugin is too old to update the vault, or ``None`` when it is not.

    A vault is shared, and each person's plugin updates on its own schedule. Someone whose
    plugin is behind must not write older managed files over newer ones.
    """
    schema = str(config.get("schemaVersion", ""))
    if version_tuple(schema) > version_tuple(SCHEMA_VERSION):
        return f"the vault is schema {schema}, which is newer than this plugin's {SCHEMA_VERSION}"
    stamped = str((config.get("managed") or {}).get("version", ""))
    if version_tuple(stamped) > version_tuple(plugin_version()):
        return f"the vault's managed files came from {PLUGIN_NAME} {stamped}, which is newer than this copy ({plugin_version()})"
    return None


def need_assets(a: argparse.Namespace) -> Path | None:
    assets = Path(a.assets).expanduser().resolve() if a.assets else default_assets()
    if assets is None or not (assets / "managed").is_dir():
        print(
            "error: the plugin's assets/vault folder was not found. Run this command from the "
            f"{PLUGIN_NAME} plugin's copy of vault.py, or pass --assets <folder>.",
            file=sys.stderr,
        )
        return None
    return assets


def cmd_init(root: Path, a: argparse.Namespace) -> int:
    assets = need_assets(a)
    if assets is None:
        return 2
    if (root / VAULT_JSON).exists():
        print(f"error: {root} is already a vault ({VAULT_JSON} exists). Use 'update'.", file=sys.stderr)
        return 2
    if root.exists() and not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 2

    managed, seeds = managed_sources(assets), seed_sources(assets)
    in_the_way = sorted(rel for rel in managed if (root / rel).exists())
    if in_the_way:
        shown = ", ".join(in_the_way[:3]) + (f", and {len(in_the_way) - 3} more" if len(in_the_way) > 3 else "")
        print(
            f"error: {root} already has files where the vault kit goes ({shown}). 'init' never overwrites a file. "
            f"If this folder is a vault that lost its {VAULT_JSON}, restore that file and use 'update'. "
            "Otherwise give an empty folder. Nothing was changed.",
            file=sys.stderr,
        )
        return 2
    for folder in FOLDERS:
        (root / folder).mkdir(parents=True, exist_ok=True)
    for rel, data in managed.items():
        write_file(root / rel, data)
        print(f"wrote   {rel}")
    for rel, data in seeds.items():
        if rel == VAULT_JSON:
            continue
        if (root / rel).exists():
            print(f"kept    {rel} (already there)")
        else:
            write_file(root / rel, data)
            print(f"wrote   {rel}")

    try:
        config = json.loads(seeds[VAULT_JSON].decode("utf-8"))
    except (KeyError, json.JSONDecodeError):
        config = {}
    config["schemaVersion"] = SCHEMA_VERSION
    config["project"] = a.project or root.name
    if a.repo:
        config["repo"] = without_sign_in(with_real_host(a.repo.strip()))
    if a.areas:
        config["areas"] = sorted(a.areas)
    config.setdefault("lexicons", {})["universal"] = f"{PLUGIN_NAME}@{plugin_version()}"
    config["managed"] = managed_block(managed)
    save_vault_json(root, config)
    print(f"wrote   {VAULT_JSON}")
    print(f"Vault ready at {root} (schema {SCHEMA_VERSION}). Run 'lint' to check it.")
    return 0


def cmd_update(root: Path, a: argparse.Namespace) -> int:
    assets = need_assets(a)
    if assets is None:
        return 2
    config = read_vault_json(root)
    if not config:
        print(f"error: {root} is not a v2 vault (no readable {VAULT_JSON}). Use 'init'.", file=sys.stderr)
        return 2
    have = str(config.get("schemaVersion", ""))
    if have.split(".")[0] != SCHEMA_VERSION.split(".")[0]:
        print(
            f"error: the vault is schema {have or '(none)'} and this plugin is {SCHEMA_VERSION}. "
            "A major version needs an upgrade, not an update.",
            file=sys.stderr,
        )
        return 2
    behind = newer_than_plugin(config)
    if behind:
        print(
            f"error: {behind}. This copy would downgrade the vault. Update the plugin first "
            f"(claude plugin update {PLUGIN_NAME}@axiom), then run this again. Nothing was changed.",
            file=sys.stderr,
        )
        return 2

    dry = a.dry_run
    tag = "[DRY] would " if dry else ""
    changed = 0
    managed, seeds = managed_sources(assets), seed_sources(assets)
    for rel, data in managed.items():
        target = root / rel
        if not target.exists():
            action = "add"
        elif file_hash(target.read_bytes()) != file_hash(data):
            action = "update"
        else:
            continue
        changed += 1
        print(f"{tag}{action:7} {rel}")
        if not dry:
            write_file(target, data)
    for rel, data in seeds.items():
        if rel == VAULT_JSON or (root / rel).exists():
            continue
        changed += 1
        print(f"{tag}{'add':7} {rel} (seed file; yours to edit from now on)")
        if not dry:
            write_file(root / rel, data)
    for folder in FOLDERS:  # every vault has every folder, empty or not (ADR-022)
        if not (root / folder).is_dir():
            changed += 1
            print(f"{tag}{'add':7} {folder}/ (folder)")
            if not dry:
                (root / folder).mkdir(parents=True, exist_ok=True)
    old = (config.get("managed") or {}).get("files") or {}
    for rel in sorted(set(old) - set(managed)):
        if (root / rel).exists():
            print(f"stale   {rel} (the plugin no longer ships it; delete it yourself if it is not needed)")

    block = managed_block(managed)
    new_config = dict(config)
    new_config["schemaVersion"] = SCHEMA_VERSION
    if not has_project_list(config):  # with a list, each project has its own setting
        new_config.setdefault("allowSelfApproval", False)
    new_config.setdefault("lexicons", {})
    new_config["lexicons"] = {**new_config["lexicons"], "universal": f"{PLUGIN_NAME}@{block['version']}"}
    new_config["managed"] = block
    if new_config != config:
        changed += 1
        print(f"{tag}{'update':7} {VAULT_JSON} (schema {SCHEMA_VERSION}, {PLUGIN_NAME} {block['version']})")
        if not dry:
            save_vault_json(root, new_config)
    print("Nothing to update." if not changed else f"{changed} file(s) {'would change' if dry else 'changed'}.")
    return 0


def listed_projects(config: dict) -> list:
    """The entries of the project list; for a vault with no list, its one project as an entry, with the old keys moved into it."""
    if has_project_list(config):
        return list(config["projects"])
    (only,) = read_projects(config)
    entry: dict = {
        "name": re.sub(r"[^a-z0-9]+", "-", only.name.casefold()).strip("-"),
        "charter": only.charter,
        "repos": [{"name": name, "url": without_sign_in(url)} for name, url in only.repos.items()],
    }
    if "ado" in config:
        entry["ado"] = config["ado"]
    return [{**entry, "allowSelfApproval": only.self_approval}]


def with_list(config: dict, entries: list) -> dict:
    """``config`` with ``entries`` as its project list, beside the vault's name.

    The old keys go only when they moved into the first entry. Beside a list that was there, they stay: lint warns about each.
    """
    moved = () if has_project_list(config) else PROJECT_KEYS
    out: dict = {}
    for key, value in config.items():
        if key not in moved and key != "projects":
            out[key] = value
        if key == "project":
            out["projects"] = entries
    out.setdefault("projects", entries)
    return out


def cmd_add(v: Vault, a: argparse.Namespace) -> int:
    """``add-project`` and ``add-repo``: write the project list. No note changes."""
    stop = lambda why: print(f"error: {why} Nothing was changed.", file=sys.stderr) or 2  # noqa: E731
    config = v.config()
    if not config:
        return stop(f"{v.root} is not a v2 vault (no readable {VAULT_JSON}).")
    behind = newer_than_plugin(config)
    if behind:
        return stop(f"{behind}. Update the plugin first.")
    if version_tuple(config.get("schemaVersion")) < version_tuple(PROJECTS_SINCE):
        return stop(f"the vault is schema {config.get('schemaVersion') or '(none)'}, and a project list needs {PROJECTS_SINCE}. Run 'update' and 'migrate' first.")

    if has_project_list(config) and not isinstance(config["projects"], list):
        return stop(f"'projects' in {VAULT_JSON} is not a list. Fix it by hand first: put each project in it as one entry.")

    url = without_sign_in(with_real_host(a.repo.strip()))
    repo = {"name": a.repo_name or repo_name(url), "url": url}
    entries = listed_projects(config)
    if a.cmd == "add-project":
        entries.append({"name": a.name, "charter": a.charter or f"{a.name}-charter", "repos": [repo], "allowSelfApproval": False})
    else:
        at = next((i for i, e in enumerate(entries) if isinstance(e, dict) and e.get("name") == a.project), None)
        if at is None:
            names = ", ".join(str(e.get("name")) for e in entries if isinstance(e, dict))
            return stop(f"no project is named '{a.project}'. This vault has {names or 'none'}.")
        repos = entries[at].get("repos") or []
        entries[at] = {**entries[at], "repos": [*(repos if isinstance(repos, list) else [repos]), repo]}
    projects = [read_project(entry, i) for i, entry in enumerate(entries, 1)]
    faults = list_faults(projects)
    if faults:
        return stop("the project list would not be valid:\n" + "".join(f"  - {fault}\n" for fault in faults))

    # Once there is another project or repo, nothing says where a change with no repo belongs.
    # A closed one stops this only while 'migrate' can still fill it in; after that, nothing can.
    nameless = [n for n in v.notes if n.type == "change" and not prop(n, "repo")]
    closed = [n for n in nameless if n.status in CLOSED and not missing_repo(n, v)]
    nameless = [n for n in nameless if n not in closed]
    if nameless and (a.cmd == "add-project" or sum(len(p.repos) for p in projects) > 1):
        how = {0: f"Set 'repo' in {VAULT_JSON} to the address of the first project's repo, then run 'migrate'.",
               1: "Run 'migrate', which fills it in while the vault has one repo."}.get(len(v.repos), "Set 'repo' on each one.")
        return stop(f"{len(nameless)} change(s) name no repo: {', '.join(change_name(n) for n in nameless)}. {how}")

    print(without_sign_in(json.dumps({"projects": entries}, indent=2, ensure_ascii=False)))
    if closed:
        print(f"note: {len(closed)} closed change(s) name no repo, and lint warns about each: {', '.join(change_name(n) for n in closed)}")
    if a.dry_run:
        print(f"[DRY] would update {VAULT_JSON}")
    else:
        save_vault_json(v.root, with_list(config, entries))
        print(f"updated {VAULT_JSON}")
    for p in projects:
        if v.resolve(p.charter) is None:
            print(f"next: write the charter of '{p.name}', [[{p.charter}]]; lint fails until it exists")
    return 0


# ---- commands ---------------------------------------------------------------
def _filter(
    v: Vault, types: set[str] | None, statuses: set[str] | None, tag: str | None, hidden: frozenset[str] = frozenset()
) -> Iterator[Note]:
    for n in v.notes:
        if types and n.type not in types:
            continue
        if statuses and n.status not in statuses:
            continue
        if not statuses and n.status in hidden:
            continue
        if tag and not any(t == tag or t.startswith(tag + "/") for t in n.tags):
            continue
        yield n


def index_line(n: Note) -> str:
    line = f"{n.name} | {n.type or '-'} | {n.status or '-'} | {n.summary or '(no summary)'}"
    if n.type != "term":
        return line
    avoid = as_list(n.fm.get("avoid"))
    if n.aliases:
        line += f" | aliases: {', '.join(n.aliases)}"
    if avoid:
        line += f" | avoid: {', '.join(avoid)}"
    return line


def cmd_index(v: Vault, a: argparse.Namespace) -> int:
    hidden = frozenset() if a.all else CLOSED
    # Tasks are many and small: left out unless asked for, to keep the index cheap.
    show_tasks = a.tasks or bool(a.type and "task" in a.type)
    project = v.project_named(a.project) if a.project else None
    if a.project and project is None:
        return 2
    for n in _filter(v, a.type, a.status, a.tag, hidden):
        if (n.type == "task" and not show_tasks) or (project is not None and not v.covers(n, project)):
            continue
        print(index_line(n))
    return 0


def reverse_edges(v: Vault) -> dict[str, list[tuple[Note, str]]]:
    """Note name -> the notes that point at it with an impact link, and which link."""
    edges: dict[str, list[tuple[Note, str]]] = {}
    links = ((n, rel, target) for n in v.notes for rel in IMPACT_REVERSE for target in n.rels[rel])
    for n, rel, target in links:
        found = v.resolve(target)
        if found:
            edges.setdefault(found.name, []).append((n, rel))
    return edges


def away(level: int) -> str:
    """How far a note is from the changed one, in plain words: "1 link away"."""
    return f"{level} link{'s' if level != 1 else ''} away"


def next_level(
    frontier: list[tuple[Note, list[str]]], edges: dict[str, list[tuple[Note, str]]], seen: set[str], level: int, lines: list[str]
) -> list[tuple[Note, list[str]]]:
    """One step outward from ``frontier``. Adds a line per note reached, and returns the new frontier."""
    reached: list[tuple[Note, list[str]]] = []
    hops = ((node, path, dep, rel) for node, path in frontier for dep, rel in edges.get(node.name, []))
    for node, path, dep, rel in hops:
        # A log records history; a change never sends it back for review.
        if dep.name in seen or dep.status in INACTIVE or dep.type == "log":
            continue
        if rel == "changes" and dep.status in CLOSED:  # only an open change still has work to collide with
            continue
        seen.add(dep.name)
        chain = path + [f"{rel}:{node.name}"]
        lines.append(f"{away(level)} | {dep.name} | {dep.type} | {dep.status} | via {' <- '.join(chain)}")
        reached.append((dep, chain))
    return reached


def weak_hits(v: Vault, start: Note, seen: set[str]) -> list[str]:
    """Plain mentions, and uses of a term's word: worth a look, not a required review."""
    patterns = [word_pattern(x) for x in {start.name, *start.aliases}]
    lines = []
    for n in v.notes:
        if n.name in seen or n.status in INACTIVE:
            continue
        if any(v.resolve(t) is start for t in n.body_links):
            lines.append(f"mention | {n.name} | {n.type} | {n.status} | links in body (weak)")
        elif start.type == "term" and any(p.search(n.prose) for p in patterns):
            lines.append(f"term-use | {n.name} | {n.type} | {n.status} | uses the term (weak)")
    return lines


def cmd_impact(v: Vault, a: argparse.Namespace) -> int:
    start = v.resolve(a.note)
    if not start:
        print(f"not found: {a.note}", file=sys.stderr)
        return 2
    edges = reverse_edges(v)
    lines = [f"# impact of changing {start.name} ({start.type}, {start.status})"]
    seen, frontier = {start.name}, [(start, [])]
    for level in range(1, a.depth + 1):
        frontier = next_level(frontier, edges, seen, level, lines)
    # Roll-up: a part's hub must re-check its summary and TL;DR.
    hubs = [hub for hub in (v.resolve(t) for t in start.rels["parent"]) if hub]
    lines += [f"rollup | {hub.name} | {hub.type} | {hub.status} | parent summary may change" for hub in hubs]
    lines += weak_hits(v, start, seen)
    print("\n".join(lines))
    return 0


def change_label(n: Note | None) -> str:
    """ADR-028: ``C3`` for a change with ``order: 3``, else empty. It is printed beside the note's name, never alone."""
    order = task_order(n)[0] if n is not None else 10**6
    return f"C{order}" if order < 10**6 else ""


def task_label(n: Note, change: Note | None = None) -> str:
    """``T5`` from the task's ``order``; ``T3.5`` when its change has ``order: 3`` (ADR-028)."""
    order = task_order(n)[0]
    if order >= 10**6:
        return n.name
    within = change_label(change)[1:]
    return f"T{within}.{order}" if within else f"T{order}"


def names_needs(change: Note) -> bool:
    """Whether the tasks of ``change`` name their needs. The change's stamp says so, never a task's ``depends_on`` key:
    one task from a newer template must not turn the rule on for a change planned in order."""
    return note_version(change) >= version_tuple(TASK_NEEDS_SINCE)


def order_needs(v: Vault) -> dict[str, Note]:
    """Task name -> the live task before it, for each open task with no need in an open change that still runs in order.

    ``migrate`` writes these as needs when it brings the change forward, so the order it was planned in is kept.
    """
    out: dict[str, Note] = {}
    for change in v.notes:
        if change.type != "change" or change.status in CLOSED or names_needs(change):
            continue
        before: Note | None = None
        for k in tasks_by_change(v).get(change.name, []):
            if k.status in INACTIVE:
                continue
            if before is not None and k.status not in CLOSED and not k.rels["depends_on"]:
                out[k.name] = before
            before = k
    return out


def can_start(n: Note, v: Vault) -> bool:
    """A task not yet started whose needs are each finished or given up (ADR-027)."""
    return n.status == TASK_WAITING and all(need.status in TASK_DONE or need.status in INACTIVE for need in task_needs(n, v))


TABLE_HEAD = "| ID | Task | Intent | Needs |\n|---|---|---|---|"
TASK_ID = re.compile(r"\s*(T\d+(?:\.\d+)?)\b")  # the ID that starts an entry of the Needs cell
CELL_BREAK = re.compile(r"(?<!\\)\|")  # "\|" is a pipe inside a link, not the end of a cell


def task_table(kids: list[Note], v: Vault, change: Note | None = None) -> str:
    """The written table of a change's Tasks section, from its task notes (ADR-027)."""
    rows = [TABLE_HEAD]
    for k in kids:
        needs = ", ".join(task_label(need, change) for need in task_needs(k, v)) or "none"
        intent = (k.summary.rstrip(".") or "-").replace("|", "\\|")  # a pipe in a summary must not end the cell
        rows.append(f"| {task_label(k, change)} | [[{k.name}]] | {intent} | {needs} |")
    return "\n".join(rows)


def table_faults(n: Note, kids: list[Note], v: Vault) -> list[str]:
    """How the written task table of change ``n`` differs from its task notes; empty when they agree."""
    rows: dict[str, set[str]] = {}
    for line in without_fences(section(n, "Tasks")).splitlines():
        cells = [c.strip() for c in CELL_BREAK.split(line.strip())[1:-1]]
        links = WIKI.findall(line)
        if line.lstrip().startswith("|") and len(cells) >= 4 and links:
            # Only the ID that starts each entry is a need: the reason after it may name another task ("T1: same file as T2").
            rows[links[0].strip().lower()] = {m.group(1) for entry in cells[3].split(",") if (m := TASK_ID.match(entry))}
    if not rows:
        return ["has no task table"]
    faults = []
    for k in kids:
        if k.name.lower() not in rows:
            faults.append(f"{task_label(k, n)} has no row")
        elif rows[k.name.lower()] != {task_label(need, n) for need in task_needs(k, v)}:
            faults.append(f"{task_label(k, n)} lists other needs")
    names = {k.name.lower() for k in kids}
    faults += [f"[[{name}]] is not a task of this change" for name in rows if name not in names]
    return faults


def repo_shown(c: Note, v: Vault) -> str:
    """``repo reports-api`` for a change, in a vault with more than one repo; empty where there is nothing to tell apart."""
    return f"repo {prop(c, 'repo') or '-'}" if len(v.repos) > 1 else ""


def cmd_tasks(v: Vault, a: argparse.Namespace) -> int:
    """Where a change stands, in one line, then its tasks in order with their needs (ADR-016, ADR-027)."""
    change = v.resolve(a.change)
    if not change or change.type != "change":
        print(f"not a change: {a.change}", file=sys.stderr)
        return 2
    kids = tasks_by_change(v).get(change.name, [])
    if a.table:
        print(task_table(kids, v, change))
        return 0
    live = [k for k in kids if k.status not in INACTIVE]
    done = [k for k in live if k.status in TASK_DONE]
    doing = [task_label(k, change) for k in live if k.status == TASK_DOING]
    planned = " ".join(as_list(change.fm.get("tasks_planned"))).strip()
    origin = lambda k: " ".join(as_list(k.fm.get("origin"))).strip()  # noqa: E731
    added = [f"{task_label(k, change)} {origin(k)}" for k in kids if origin(k) and origin(k) != PLANNED_ORIGIN]
    short = change_label(change)
    line = f"{short + ' ' if short else ''}{change.name}: {len(done)} of {len(live)} {min(TASK_DONE, default='finished')}"
    line += f", {planned} planned." if planned else "."
    if doing:
        line += f" {TASK_DOING.capitalize()} {', '.join(doing)}."
    ready = [task_label(k, change) for k in live if can_start(k, v)] if names_needs(change) else []  # an older change runs in order, so nothing is said
    if ready:
        line += f" Can start: {', '.join(ready)}."
    if added:
        line += f" Added: {', '.join(added)}."
    if repo_shown(change, v):
        line += f" {repo_shown(change, v).capitalize()}."
    print(line)
    for k in kids:
        commit = " ".join(as_list(k.fm.get("commit"))) or "-"
        needs = ", ".join(task_label(need, change) for need in task_needs(k, v))
        named = f"{task_label(k, change)} {k.name}" if short else task_label(k, change)  # a short name sits beside the note's name
        print(f"{named} | {k.status} | {commit} | {origin(k) or '-'} | {k.summary or k.name}" + (f" | needs {needs}" if needs else ""))
    return 0


def change_name(c: Note) -> str:
    """``C3 missing-objects``, or the bare name for a change with no order (ADR-028)."""
    return f"{change_label(c)} {c.name}".strip()


def change_line(c: Note, v: Vault, tasks: dict[str, list[Note]]) -> tuple[str, bool]:
    """One line for a change in ``work``, and whether the change itself can start."""
    live = [k for k in tasks.get(c.name, []) if k.status not in INACTIVE]
    done = sum(k.status in TASK_DONE for k in live)
    parts = [change_name(c), c.status, *filter(None, [repo_shown(c, v)]), f"{done} of {len(live)} {min(TASK_DONE, default='finished')}"]
    needs = [n for n in (v.resolve(t) for t in c.rels["depends_on"]) if n is not None and n.type == "change"]
    waiting = [n for n in needs if n.status not in CHANGE_CLOSED and n.status not in INACTIVE]
    if needs:
        parts.append("needs " + ", ".join(change_name(n) + ("" if n in waiting else f" ({n.status})") for n in needs))  # a dropped need never reads as shipped
    startable = c.status == CHANGE_READY and not waiting
    if startable:
        parts.append("can start")
    elif c.status == CHANGE_STARTED and names_needs(c):
        ready = [task_label(k, c) for k in live if can_start(k, v)]
        if ready:
            parts.append(f"can start {', '.join(ready)}")
    return " | ".join(parts), startable


def cmd_work(v: Vault, a: argparse.Namespace) -> int:
    """A design's or an epic's changes, grouped by epic, with what can start now. It writes nothing (ADR-025, ADR-028).

    With a project and no note, it shows each open change of that project.
    """
    project = v.project_named(a.project) if a.project else None
    if a.project and project is None:
        return 2
    start = v.resolve(a.note) if a.note else None
    if (a.note or project is None) and (not start or start.type not in {"design", "epic"}):
        print(f"not a design or an epic: {a.note}" if a.note else "name a design or an epic, or a project with --project", file=sys.stderr)
        return 2
    tasks, members = tasks_by_change(v), citers(v, "epic")
    by_order = lambda notes: sorted(notes, key=task_order)  # noqa: E731
    if start is None:
        changes = by_order(c for c in v.notes if c.type == "change" and c.status not in CLOSED and v.covers(c, project))
        epics = sorted({e.name: e for c in changes for e in linked(c, v, "epic") if e.type == "epic"}.values(), key=lambda e: e.name)
    elif start.type == "epic":
        changes = by_order(c for c in members.get(start.name, []) if c.type == "change")
        epics = [start]
    else:
        changes = by_order(c for c in citers(v, "parent").get(start.name, []) if c.type == "change")
        epics = sorted({e.name: e for e in [*(n for n in citers(v, "parent").get(start.name, []) if n.type == "epic"),
                                            *(e for c in changes for e in linked(c, v, "epic") if e.type == "epic")]}.values(), key=lambda e: e.name)
    if start is not None and project is not None:
        changes = [c for c in changes if v.covers(c, project)]
        epics = [e for e in epics if e is start or v.covers(e, project)]
    groups: list[tuple[str, list[Note]]] = []
    for e in epics:
        want = epic_status(members.get(e.name, []))
        head = f"Epic {e.name}: {e.status}" + (f" (its changes give {want})" if e.status != want else "")
        groups.append((head, [c for c in changes if e in linked(c, v, "epic")]))
    loose = [c for c in changes if not any(e.type == "epic" for e in linked(c, v, "epic"))]
    grouped = start is None or start.type == "design"
    if loose and grouped:
        groups.append(("No epic", loose))
    lines, can = [], []
    for head, group in groups:
        lines.append(head)
        if not group:
            lines.append("  (no change yet)")
        for c in group:
            text, startable = change_line(c, v, tasks)
            lines.append(f"  {text}")
            if startable:
                can.append(change_name(c))
    started = [change_name(c) for c in changes if c.status == CHANGE_STARTED]
    if start is None:
        top = f"{project.name}: project. {len(changes)} open change(s)"
    else:
        top = f"{start.name}: {start.type}, {start.status}. {len(changes)} change(s)" + (f" of {project.name}" if project is not None else "")
    top += f" in {len(epics)} epic(s)" if grouped else ""
    top += f", {len(loose)} in none." if loose and grouped else "."
    if started:
        top += f" {CHANGE_STARTED.capitalize()}: {', '.join(started)}."
    if can:
        top += f" Can start: {', '.join(can)}."
    print("\n".join([top, *lines]))
    return 0


NO_MATCH, WRONG_REPO = 3, 4


def git(*args: str, at: Path | None = None) -> str | None:
    """What git prints in the working folder, or in the folder ``at``; ``None`` when it fails or is not there."""
    env = None
    if at is not None:  # a git hook names its own repo in these, and they would win over the folder
        env = {k: val for k, val in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_COMMON_DIR")}
    try:
        done = subprocess.run([program("git"), *args], cwd=at, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def working_origin() -> str:
    """The ``origin`` address of the working folder's repo; ``""`` when it has none, or git cannot say."""
    return git("remote", "get-url", "origin") or ""


def repos_at(v: Vault, origin: str) -> tuple[str, list[tuple[Project, str]]]:
    """The address of an origin, and each project and repo name in the vault's settings that has it. One is a match."""
    address = repo_address(origin)
    if address not in {repo_address(url) for url in v.repos.values()}:
        address = repo_address(with_real_host(origin))
    return address, [(p, name) for p in v.projects for name, url in p.repos.items() if address and repo_address(url) == address]


def cmd_repo(v: Vault, a: argparse.Namespace, quiet: bool = False) -> int:
    """The repo and the project of the working folder, and whether a change is built there. It never guesses.

    ``quiet`` leaves out the answer, and still prints an error.
    """
    change = v.resolve(a.change) if a.change else None
    if a.change and (not change or change.type != "change"):
        print(f"not a change: {a.change}", file=sys.stderr)
        return 2
    listed = any(p.listed for p in v.projects)
    origin = working_origin() if a.origin is None else a.origin.strip()
    address, here = repos_at(v, origin)
    names = ", ".join(sorted(v.repos)) or "no repo"
    if len(here) != 1 and listed:
        if here:
            why = f"{address} is listed more than once in {VAULT_JSON}; run 'lint'"
        elif origin:
            shown = address or without_sign_in(origin)
            why = f"this folder's origin, {shown}, is not in {VAULT_JSON}, which lists {names}"
        else:
            why = f"this folder has no git origin, so its repo is not known; {VAULT_JSON} lists {names}"
        print(f"error: {why}. Ask which repo is meant; never guess.", file=sys.stderr)
        return NO_MATCH

    # A vault with no list has one project, and nothing in it stops a person: that is how it worked before the list.
    project, repo = here[0] if len(here) == 1 else (v.projects[0], next(iter(v.repos), ""))
    if change is not None and listed:
        wanted = prop(change, "repo") or (repo if len(v.repos) == 1 else "")
        if not wanted:
            print(f"error: {change_name(change)} names no repo. Set its 'repo' to one of {names} first.", file=sys.stderr)
            return WRONG_REPO
        if wanted not in v.repos:
            print(f"error: {change_name(change)} names the repo '{wanted}', which is not in {VAULT_JSON}. It lists {names}.", file=sys.stderr)
            return WRONG_REPO
        if wanted != repo:
            print(f"error: {change_name(change)} is built in {wanted} ({without_sign_in(v.repos[wanted])}), and this folder is {repo}. Work in a clone of {wanted}.", file=sys.stderr)
            return WRONG_REPO
    if not quiet:
        print(f"repo: {repo or '-'}\nproject: {project.name or '-'}\nself-approval: {'on' if project.self_approval else 'off'}")
    return 0


BRANCH_STORY = re.compile(r"(?:^|/)(\d+)(?=-|$)")  # 12-new-column, or users/alex/12-new-column
COMMIT_ID = re.compile(r"\b[0-9a-f]{7,40}\b")


def branch_changes(v: Vault, branch: str) -> list[Note]:
    """The open changes that this branch of the working folder's repo can be for. One is certain.

    The repo matters: two repos of one vault can both have an issue 12.
    """
    _, here = repos_at(v, working_origin())
    if len(here) != 1 and any(p.listed for p in v.projects):
        return []
    repo = here[0][1] if len(here) == 1 else ""
    story = BRANCH_STORY.search(branch)
    found = []
    for n in v.notes:
        if n.type != "change" or n.status in CLOSED or (repo and prop(n, "repo") not in ("", repo)):
            continue
        if branch.rsplit("/", 1)[-1] == n.name or (story and story.group(1) in as_list(n.fm.get("ado"))):
            found.append(n)
    return found


# Git runs a post-commit hook after the commit is made, so it can never stop one. It ends with 0 all the same.
# It runs no code of the branch that is checked out: install copies this script and its schema into the clone's .git
# folder, which no branch can change, and the hook runs that copy. It does not use uv, which reads settings, and the
# Python to use, from the working folder. "-I" keeps Python from loading modules from there.
# The paths are in the clone's own git settings, which are never committed: they differ per workstation.
# All worktrees share those settings. A vault inside the repo is kept as a path from its top, where git runs the
# hook, so each worktree is compared with its own notes. The vault is only read.
HOOK_TEXT = """#!/bin/sh
# axiom-design: compares each commit with the change's task notes. vault.py commit-check --hook remove takes it out.
vault=$(git config --local --get axiom.vault) || exit 0
python=$(git config --local --get axiom.python)
script="$(git rev-parse --git-common-dir)/axiom/scripts/vault.py"
if [ -f "$vault/_meta/vault.json" ] && [ -f "$script" ] && [ -f "$python" ]; then
  "$python" -I "$script" "$vault" commit-check || echo "axiom: the task notes were not checked."
else
  echo "axiom: the task notes were not checked, because the vault, the script, or Python was not found."
fi
exit 0
"""
HOOK_VAULT, HOOK_PYTHON, HOOK_ANSWER = "axiom.vault", "axiom.python", "axiom.commitcheck"  # git settings of the clone


def hook_files(common: Path) -> dict[str, tuple[Path, bytes]]:
    """Each file that install writes in the clone's ``.git`` folder: the git setting that keeps its hash, its place, and its bytes.

    The hook is first, and the script is before its schema, so that remove empties the inner folder first.
    """
    return {"axiom.hook": (common / "hooks" / "post-commit", HOOK_TEXT.encode("utf-8")),
            "axiom.script": (common / "axiom" / "scripts" / "vault.py", Path(__file__).resolve().read_bytes()),
            "axiom.schema": (common / "axiom" / SCHEMA_FILE, schema_path().read_bytes())}


def hook_owners(common: Path) -> dict[str, str]:
    """Whose each of those files is: ``ours``, ``other``, or ``""`` when nothing is there. Only ours is ever replaced or deleted.

    A file is ours when it still has the hash that install kept. A link, or a Windows junction, can lead to a file
    that other clones share, or to nothing, so what is behind one is never ours.
    """
    owners, real = {}, hook_files(common.resolve())
    for key, (path, _) in hook_files(common).items():
        blocked = any(os.path.lexists(p) and not p.is_dir() for p in path.parents)  # a file in the place of a folder
        if blocked or path.resolve() != real[key][0]:
            owners[key] = "other"
        elif not os.path.lexists(path):
            owners[key] = ""
        else:
            ours = path.is_file() and file_hash(path.read_bytes()) == git("config", "--local", "--get", key)
            owners[key] = "ours" if ours else "other"
    return owners


def hook_python() -> Path:
    """The Python behind this one. ``uv run`` can use a temporary environment, which uv may delete later."""
    return Path(getattr(sys, "_base_executable", "") or sys.executable).resolve()


def hook_runs(common: Path) -> bool:
    """Whether the files and the Python that the hook needs are there."""
    return all(path.is_file() for path, _ in hook_files(common).values()) and Path(git("config", "--local", "--get", HOOK_PYTHON) or "-").is_file()


def hook_version(v: Vault, common: Path) -> str:
    """What a no to an update is about: what install would put in this clone, and whether the hook there can run."""
    state = f"{vault_setting(v)}\n{hook_runs(common)}".encode("utf-8")
    return file_hash(b"\n".join([state, *(data for _, data in hook_files(common).values())]))


def hook_state(v: Vault, common: Path) -> str:
    """``installed``, ``outdated`` when it runs another version of this script, reads another vault, or cannot run,
    ``kept`` when a person said no to replacing that with this version, ``declined``, ``missing``,
    or ``other`` when the clone has a hook, a hooks folder, or a file in the hook's place that is not ours."""
    owners = hook_owners(common)
    if git("config", "--get", "core.hooksPath") or "other" in owners.values():
        return "other"
    if not owners["axiom.hook"]:
        return "declined" if git("config", "--local", "--get", HOOK_ANSWER) == "declined" else "missing"
    same = hook_runs(common) and all(file_hash(path.read_bytes()) == file_hash(data) for path, data in hook_files(common).values())
    if same and git("config", "--local", "--get", HOOK_VAULT) == vault_setting(v):  # the vault can have moved
        return "installed"
    return "kept" if git("config", "--local", "--get", HOOK_ANSWER) == hook_version(v, common) else "outdated"


def save_setting(key: str, value: str | None) -> None:
    """Write a git setting of the clone, or take it out with ``None``, and read it back: git refuses while its file is locked."""
    git("config", "--local", *((key, value) if value is not None else ("--unset-all", key)))
    if git("config", "--local", "--get", key) != value:
        raise OSError(0, "git refused the change", "this clone's git settings")


def remove_hook(common: Path) -> None:
    """Delete what install wrote and nobody changed, also when the hook is gone or git uses another hooks folder by now.

    A hook that a person changed still calls the script and reads the settings, so then all of it stays.
    """
    owners = hook_owners(common)
    if owners["axiom.hook"] == "other" or not git("config", "--local", "--get", "axiom.hook"):
        return
    for key, (path, _) in hook_files(common).items():
        if owners[key] == "ours":
            path.unlink()
        if owners[key] != "other" and key != "axiom.hook":
            with contextlib.suppress(OSError):  # it is not there, or a file of someone else is in it
                path.parent.rmdir()
    for key in (HOOK_VAULT, HOOK_PYTHON, HOOK_ANSWER, *reversed(owners)):  # the hook's own last: while it is there, remove can run again
        save_setting(key, None)


def commit_hook(v: Vault, wanted: str) -> int:
    """Look at, add, decline, or remove the hook of this clone. All its worktrees share it."""
    folder = git("rev-parse", "--git-common-dir")
    if folder is None:
        print("error: this folder is not in a git repo", file=sys.stderr)
        return 2
    common = Path.cwd() / folder  # not resolved: hook_owners looks for a link
    state = hook_state(v, common)
    if wanted == "decline" and state == "missing":
        save_setting(HOOK_ANSWER, "declined")
        state = "declined"
    elif wanted == "decline" and state == "outdated":
        save_setting(HOOK_ANSWER, hook_version(v, common))
        state = "kept"
    elif wanted == "remove":
        remove_hook(common)
        state = hook_state(v, common)
    elif wanted == "install" and state != "other":
        if len(repos_at(v, working_origin())[1]) != 1 and any(p.listed for p in v.projects):
            print(f"error: this folder's repo is not in {VAULT_JSON}, so it has no changes to check", file=sys.stderr)
            return NO_MATCH
        python, trees = hook_python(), git("worktree", "list", "--porcelain") or ""
        if any(python.is_relative_to(Path(line[9:]).resolve()) for line in trees.splitlines() if line.startswith("worktree ")):
            print(f"error: this Python is inside the repo ({python}), where a branch can change it. Use one from outside", file=sys.stderr)
            return 2
        for key, value in ((HOOK_VAULT, vault_setting(v)), (HOOK_PYTHON, python.as_posix()), (HOOK_ANSWER, None)):
            save_setting(key, value)
        for key, (path, data) in reversed(hook_files(common).items()):  # the hook last, when what it runs is there
            path.unlink(missing_ok=True)  # with the old file gone, a stop halfway leaves nothing that looks like a person's
            save_setting(key, file_hash(data))
            write_file(path, data)
        hook_files(common)["axiom.hook"][0].chmod(0o755)
        state = "installed"
    print(f"hook: {state}")
    if state == "outdated":
        print("It runs another version of this script, reads the vault at another path, or its files or its Python are gone. --hook install replaces them.")
    if state == "other":
        print("This clone has its own post-commit hook, hooks folder, or files in .git/axiom, or one of them is a link. They are left alone. Run commit-check <change> --base before each push.")
    return 0


def folder_in_repo(v: Vault) -> str:
    """The vault's path from the top of the working folder's repo; ``""`` when it is outside it, or is the repo itself."""
    here, there = git("rev-parse", "--git-common-dir"), git("rev-parse", "--git-common-dir", at=v.root)
    if here is None or there is None or (Path.cwd() / here).resolve() != (v.root / there).resolve():
        return ""
    return (git("rev-parse", "--show-prefix", at=v.root) or "").rstrip("/")


def vault_setting(v: Vault) -> str:
    """Where the hook finds the vault: from the top of the repo when it is inside it, the full path when it is not."""
    return folder_in_repo(v) or v.root.as_posix()


def vault_here(v: Vault, folder: str) -> Vault | None:
    """The copy of an embedded vault in this worktree: each worktree has the notes of its own branch. ``None`` when it has no copy."""
    top = git("rev-parse", "--show-toplevel")
    copy = (Path(top) / folder).resolve() if top and folder else v.root
    if copy == v.root:
        return v
    return Vault(copy) if (copy / VAULT_JSON).is_file() else None


def cmd_commit_check(v: Vault, a: argparse.Namespace) -> int:
    """What the commits of this branch leave to write in the task notes. It reads git and the vault, and changes no note."""
    if a.hook:
        try:
            return commit_hook(v, a.hook)
        except OSError as exc:
            print(f"error: {exc.filename or 'a file of the hook'} could not be changed ({exc.strerror or exc}). Correct that, then run --hook {a.hook} again", file=sys.stderr)
            return 2
    folder = folder_in_repo(v)
    here = vault_here(v, folder)
    if here is None:  # the notes of the other checkout are another branch's, and could name these commits
        print(f"error: nothing was checked, because this branch has no vault at {folder}. Bring in the branch that has it, then check again", file=sys.stderr)
        return NO_MATCH
    v = here
    # Each commit that updates a note of an embedded vault would be one more that no task names, without end.
    outside = [":(top)", f":(top,exclude,literal){folder}"] if folder else []
    if a.change:
        code = cmd_repo(v, argparse.Namespace(change=a.change, origin=None), quiet=True)
        if code:
            return code
        change = v.resolve(a.change)
    else:
        branch = git("symbolic-ref", "--short", "-q", "HEAD") or ""
        found = branch_changes(v, branch)
        if len(found) != 1:
            if not a.base:
                return 0  # the hook runs on every branch, and most are not for a change
            # Silence before a push would look like a check that passed.
            which = f"{len(found)} changes fit ({', '.join(change_name(n) for n in found)})" if found else "no open change fits"
            print(f"error: nothing was checked, because {which} the branch '{branch or 'HEAD'}'. Name the change: commit-check <change> --base {a.base}", file=sys.stderr)
            return NO_MATCH
        change = found[0]
    kids = tasks_by_change(v).get(change.name, [])
    named = [c for k in kids for value in as_list(k.fm.get("commit")) for c in COMMIT_ID.findall(value.lower())]
    span = [f"{a.base}..HEAD"] if a.base else ["HEAD^!"]  # that one commit, also when it is the first
    # COMMIT_ID reads seven characters or more, and a clone's core.abbrev can ask for fewer.
    log = git("log", "--abbrev=7", "--no-merges", "--format=%H %h %s", *span, "--", *outside)
    if log is None:
        print(f"error: git cannot list the commits since {a.base or 'the last one'}; fetch it, or name another --base", file=sys.stderr)
        return 2
    commits = [line.split(" ", 2) for line in log.splitlines()]  # a commit with no message has two parts, or an empty third
    missing = [(short, "".join(subject) or "(no message)") for full, short, *subject in commits if not any(full.startswith(c) for c in named)]
    if a.base:
        if not missing:
            print(f"{change_name(change)}: every commit is in a task note.")
            return 0
        print(f"{change_name(change)}: no task note names these commits. Write each one in its task's 'commit', or write the task that is missing.")
        for short, subject in missing:
            print(f"{short} {subject}")
        return 0
    if not missing:
        return 0
    commit = missing[0][0]
    doing = [task_label(k, change) for k in kids if k.status == TASK_DOING]
    if doing:
        print(f"{change_name(change)}: {', '.join(doing)} {TASK_DOING}. Set the task that commit {commit} finishes to done, with that commit in its note.")
    else:
        print(f"{change_name(change)}: no task is {TASK_DOING}, so commit {commit} has no task. Correct the task notes now: write or start its task, then name the commit in it.")
    if change.status != CHANGE_STARTED:
        print(f"{change_name(change)} is {change.status}, and its branch has commits. Set it {CHANGE_STARTED}.")
    return 0


RELEASE_QUESTIONS = (
    "What can the product do now?",
    "What must someone running it do differently?",
    "Who must be told, and what must be migrated?",
)


def close_check(v: Vault, change: Note) -> int:
    """Step 1 of the close: what to re-read before the parts are updated."""
    print(f"# close check: {change.name} ({change.status})")
    since = prop(change, "created")
    if not change.rels["changes"]:
        print("alters | no note named | ask which notes the change altered; \"none\" is an answer")
    for target in change.rels["changes"]:
        part = v.resolve(target)
        if not part:
            print(f"alters | {target} | not found")
            continue
        checked = f"verified {prop(part, 'verified') or 'never'}" if is_capability_part(part, v) else part.type
        print(f"alters | {part.name} | {checked} | owner {prop(part, 'owner') or '-'}")
        others = [c for c in v.notes if c is not change and c.type == "change" and c.status in CHANGE_CLOSED
                  and any(v.resolve(t) is part for t in c.rels["changes"]) and prop(c, "closed_on") >= since]
        for c in others:  # another close got there first: read the part as it is now
            print(f"closed since | {c.name} | closed_on {prop(c, 'closed_on')} | altered {part.name}")
    for target in change.rels["depends_on"]:
        dep = v.resolve(target)
        print(f"relies on | {target} | {dep.type if dep else 'not found'} | {dep.status if dep else '-'}")
    return 0


def close_pending(v: Vault) -> int:
    """Changes that may have merged and wait for their close: the skill checks each branch in git."""
    waiting = [c for c in v.notes if c.type == "change" and c.status in GATE_OPEN and c.status not in CLOSED]
    for c in waiting:
        repo = f" | {repo_shown(c, v)}" if repo_shown(c, v) else ""
        print(f"{c.name} | {c.status}{repo} | pr {prop(c, 'pr') or '-'} | ado {prop(c, 'ado') or '-'} | merged_by {prop(c, 'merged_by') or '-'}")
    print(f"{len(waiting)} change(s) not closed.")
    return 0


def close_release(v: Vault, change: Note, today: str) -> int:
    """Write the release note from the three answers. A release note is never edited, so an existing one is kept."""
    answers = close_answers(change)
    texts = [answers.get(q, "") for q in RELEASE_QUESTIONS]
    if not all(texts):
        missing = [q for q, a in zip(RELEASE_QUESTIONS, texts) if not a]
        print(f"error: {change.name} has no answer to: {'; '.join(missing)}. \"Nothing\" is an answer, written.", file=sys.stderr)
        return 1
    name = f"{change.name}-release"
    path = change.path.parent / f"{name}.md"  # beside its change, in 55-changes/{change}/ (ADR-022)
    folder = path.parent.relative_to(v.root).as_posix()
    if path.exists():
        print(f"error: {folder}/{name}.md exists; a release note is never edited", file=sys.stderr)
        return 1
    words = texts[0].split()
    summary = " ".join(words[:SUMMARY_MAX_WORDS]).replace("\\", "\\\\").replace('"', "'")
    status = TYPE_STATUSES.get("release", [""])[0]
    head = (f'---\ntype: release\nschema: "{TEMPLATE_VERSION.get("release", SCHEMA_VERSION)}"\nstatus: {status}\n'
            f'summary: "{summary}"\nparent: "[[{change.name}]]"\ncreated: "{today}"\n---\n\n')
    body = f"# {change.name}: release note\n\nRead off the close of [[{change.name}]]. Never edited.\n"
    body += "".join(f"\n## {q}\n{a}\n" for q, a in zip(RELEASE_QUESTIONS, texts))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(head + body, encoding="utf-8")
    print(f"wrote {folder}/{name}.md")
    return 0


def cmd_close(v: Vault, a: argparse.Namespace) -> int:
    """``close <change> --check``, ``close --pending``, ``close <change> --release``. Free of git and ADO."""
    if a.pending:
        return close_pending(v)
    change = v.resolve(a.change) if a.change else None
    if not change or change.type != "change":
        print(f"not a change: {a.change or '(none given)'}", file=sys.stderr)
        return 2
    if a.release:
        return close_release(v, change, a.today or dt.date.today().isoformat())
    return close_check(v, change)


# ---- review: comments and status, in every type of note --------------------------
def review_record(n: Note, v: Vault) -> dict[str, str]:
    """Where a review of ``n`` is recorded: a design's log, a decision's own Decision log, or the History section."""
    parent = next((p for p in (v.resolve(t) for t in n.rels["parent"]) if p is not None), None)
    hub = n if n.type == "design" else parent if n.type == "part" and parent is not None and parent.type == "design" else None
    if hub is not None:
        log = next((x for x in v.notes if x.type == "log" and (x.name == f"{hub.name}.log" or v.resolve(" ".join(x.rels["parent"])) is hub)), None)
        return {"note": log.name if log else f"{hub.name}.log", "section": "", "next": next_row(log.body if log else "", "R")}
    if n.type == "decision" and re.search(r"^## Decision log\s*$", n.body, re.M):
        return {"note": n.name, "section": "Decision log", "next": ""}  # it keeps the columns it has
    return {"note": n.name, "section": "History", "next": next_row(section(n, "History"), "H")}


def next_row(text: str, letter: str) -> str:
    used = [int(m) for m in re.findall(rf"^\|\s*{letter}(\d+)\s*\|", text, re.M)]
    return f"{letter}{max(used, default=0) + 1:02}"


def read_comments(n: Note, v: Vault) -> dict:
    """The open comments of ``n`` and its answers to check, each with its section and line."""
    data = n.path.read_bytes()
    text = data.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    body = parse_frontmatter(text)[1]
    above = text[: len(text) - len(body)].count("\n")
    prose = without_code(body, keep_place=True)
    comments, answers = [], []
    for m in REVIEW_COMMENT.finditer(prose) if n.type not in NO_COMMENT_TYPES else ():
        headings = re.findall(r"^#{2,6} +(.+?)\s*$", prose[: m.start()], re.M)
        place = {"section": headings[-1] if headings else "", "line": above + body.count("\n", 0, m.start()) + 1}
        words = body[m.start() + 2 : m.end() - 2].strip()  # from the note itself: a comment can quote code
        if ANSWER_MARKER.match(m[0]):
            answers.append({"record": words.removeprefix("ANSWERED").lstrip(": "), **place})
            continue
        named = re.match(rf"({'|'.join(COMMENT_KINDS)})\b:?\s*", words)
        comments.append({"kind": named[1] if named else "REVIEW", "text": " ".join(words[named.end() if named else 0 :].split()), **place})
    return {
        "note": n.name, "path": n.rel, "type": n.type, "status": n.status, "version": file_hash(data),
        "managed": n.rel in managed_paths(v), "unclosed": n.type not in NO_COMMENT_TYPES and prose.count("%%") % 2 == 1,
        "record": review_record(n, v), "comments": comments, "answers": answers,
    }


def cmd_comments(v: Vault, a: argparse.Namespace) -> int:
    n = v.resolve(a.note)
    if n is None:
        print(f"not found: {a.note}", file=sys.stderr)
        return 2
    if n.type in NO_COMMENT_TYPES:
        print(f"error: {n.rel} is of type '{n.type}', where a %% comment is only text. There is nothing to answer.", file=sys.stderr)
        return 2
    found = read_comments(n, v)
    if a.json:
        print(json.dumps(found, indent=2, ensure_ascii=False))
        return 0
    record = found["record"]
    print(f"{n.name}: {n.type}, {n.status}. {len(found['comments'])} open comment(s), {len(found['answers'])} answer(s) to check. Version {found['version']}.")
    if found["managed"]:
        print("managed: the plugin owns this file, and the next update replaces it. Answer nothing here.")
    else:
        where = f"[[{record['note']}]]" + (f", section {record['section']}" if record["section"] else "")
        print(f"record: {where}" + (f", next {record['next']}" if record["next"] else ""))
    if found["unclosed"]:
        print("unclosed: a %% has no partner, so the comments below may be cut wrong. Fix it first.")
    for c in found["comments"]:
        print(f"comment | line {c['line']} | {c['section'] or '-'} | {c['kind']} | {c['text']}")
    for c in found["answers"]:
        print(f"answer | line {c['line']} | {c['section'] or '-'} | {c['record'] or '-'}")
    return 0


STATUS_SKILLS = {"change": "change", "epic": "change", "task": "change", "release": "vault-close", "capability": "capability"}  # they move these
UX_NOTE = re.compile(r"\.ux(-\d+-[a-z0-9-]+)?$")  # a stage of the UX flow has gates of its own
NO_OWNER_TYPES = {"part", "term"}  # their templates have no owner
LEVELS = ("low", "medium", "high")
PASS, FAIL, ASK = "pass", "fail", "ask"


@dataclass
class Check:
    """One check before a status change. ``ASK`` is a question no script can settle."""

    id: str
    result: str
    text: str
    overrule: bool = True  # False: it held before this command existed, and stays mandatory


def written(n: Note, heading: str, v: Vault) -> str:
    """The text under a heading, or ``""`` while it is still the template's."""
    text = section(n, heading).strip()
    try:
        template = parse_frontmatter((v.root / "_meta" / "templates" / f"{n.type}.md").read_text(encoding="utf-8-sig"))[1]
    except OSError:
        return text
    m = re.search(rf"^## {re.escape(heading)}\s*\n(.*?)(?=^## |\Z)", template, re.S | re.M)
    return "" if m and text == m[1].strip() else text


def filled_check(n: Note, heading: str, v: Vault, question: str) -> Check:
    """A section must say something; whether it says enough is for a person."""
    name = heading.lower().replace(" ", "-")
    return Check(name, ASK, question) if written(n, heading, v) else Check(name, FAIL, f"'{heading}' is empty")


LIST_ITEM = re.compile(r"(?:[-*+]|\d+[.)])(?:[ \t]+|$)(?:\[(.)\](?:[ \t]+|$))?(.*)")  # its checkbox, and its words
NAMES_OWNER = re.compile(r"\bowner\s*:\**\s*\S|\(owner\b", re.I)  # "Owner: Alex", and not a question about an owner


def open_questions(n: Note) -> tuple[list[str], str]:
    """The questions still open under Open questions, each with the lines below it, and any text that is in no list."""
    items: list[str] = []
    loose: list[str] = []
    is_open = False
    for line in without_code(section(n, "Open questions")).splitlines():
        m = LIST_ITEM.match(line)
        if m:
            is_open = m[1] in {None, " "} and bool(m[2].strip())
            if is_open:
                items.append(m[2].strip())
        elif line[:1].isspace() or not line.strip():
            if is_open and line.strip():
                items[-1] += f" {line.strip()}"
        else:
            is_open = False
            loose.append(line.strip())
    return items, " ".join(loose)


def questions_check(n: Note) -> Check:
    items, loose = open_questions(n)
    unowned = [q for q in items if not NAMES_OWNER.search(q)]
    if unowned:
        return Check("open-questions", ASK, f"does each open question have an owner? These name none as 'Owner: ...': {' / '.join(unowned)}", False)
    if loose and not re.match(r"(none|no open questions|nothing)\b", loose, re.I):
        return Check("open-questions", ASK, "Open questions has text that is not a list. Does each question in it have an owner?", False)
    return Check("open-questions", PASS, f"{len(items)} open question(s), each with an owner" if items else "no open question", False)


def proposed_checks(n: Note, v: Vault) -> list[Check]:
    out = [Check("summary", PASS if prop(n, "summary") else FAIL, "it has a summary" if prop(n, "summary") else "it has no summary")]
    if n.type not in NO_OWNER_TYPES:
        owner = prop(n, "owner")
        out.append(Check("owner", PASS if owner else FAIL, f"its owner is {owner}" if owner else "it has no owner"))
    if n.type in {"design", "part"}:
        out.append(questions_check(n))
    return out


def term_check(n: Note, v: Vault) -> Check:
    """No other term may have this name, or one of its aliases, in the same context."""
    def names(t: Note) -> set[str]:
        return {re.sub(r"\s*\([^)]*\)$", "", w).strip().casefold() for w in (t.name, *t.aliases)}

    context = prop(n, "context").casefold()
    same = [t for t in v.notes if t is not n and t.type == "term" and t.status not in INACTIVE
            and prop(t, "context").casefold() == context and names(t) & names(n)]
    if same:
        return Check("one-meaning", FAIL, f"{', '.join(f'[[{t.name}]]' for t in same)} has the same name or alias in the same context")
    return Check("one-meaning", PASS, "no other term has its name or an alias in the same context")


def risk_checks(n: Note) -> list[Check]:
    out = []
    for key in ("likelihood", "impact"):
        value = prop(n, key)
        out.append(Check(key, PASS if value in LEVELS else FAIL, f"{key} is {value or 'empty'}" + ("" if value in LEVELS else f"; use {', '.join(LEVELS)}")))
    m = re.search(r"\*\*Response:?\*\*:?(.*?)(?=^\s*\*\*|^#|\Z)", n.body, re.S | re.M)  # up to the next bold label or heading
    response = m[1].strip() if m else ""
    said = bool(response) and "avoid | reduce | transfer | accept" not in response  # the template's words
    out.append(Check("response", PASS if said else FAIL, "it says how the risk is handled" if said else "its Response is not filled in"))
    return out


def measures_check(n: Note, v: Vault) -> Check:
    """Each success measure of a charter links a requirement, or says that one is needed."""
    items = re.findall(r"^(?:[-*+]|\d+[.)]) +(\S.*)$", written(n, "Success measures", v), re.M)
    if not items:
        return Check("success-measures", FAIL, "it lists no success measure")
    loose = [i for i in items if not re.search(r"needs? a requirement|requirement (is )?needed", i, re.I)
             and not any((t := v.resolve(w)) is not None and t.type == "requirement" for w in WIKI.findall(i))]
    if loose:
        return Check("success-measures", FAIL, f"these link no requirement, and do not say that one is needed: {' / '.join(loose)}")
    return Check("success-measures", PASS, f"{len(items)} success measure(s), each with a requirement")


def type_checks(n: Note, v: Vault) -> list[Check]:
    """What one type of note needs before a person accepts it."""
    if n.type in {"design", "part", "decision"}:
        out = [Check("facts", ASK, "is every claim it relies on checked against documentation, source, or a quick test?", False)]
        replaced = [r for r in (v.resolve(t) for t in n.rels["supersedes"]) if r is not None and r.status not in REPLACED]
        if replaced:
            out.append(Check("replaces", ASK, f"mark {', '.join(f'[[{r.name}]]' for r in replaced)} as superseded in the same step", False))
        return out
    if n.type == "requirement":
        return [filled_check(n, "Fit criterion", v, "is the fit criterion a number, a test, or a check someone can run?")]
    if n.type == "principle":
        return [filled_check(n, "Rule", v, "can the rule be tested?"), filled_check(n, "Check", v, "does Check say how to test it?")]
    if n.type == "term":
        return [term_check(n, v)]
    if n.type == "risk":
        return risk_checks(n)
    if n.type == "research":
        return [filled_check(n, "Findings", v, "does each finding have evidence and a confidence?")]
    if n.type == "runbook":
        if re.search(r"\b\d{4}-\d{2}-\d{2}\b", section(n, "Verify")):
            return [Check("followed", ASK, "has someone followed the steps on the date under Verify?")]
        return [Check("followed", FAIL, "Verify does not say when someone followed the steps, as a date")]
    if n.type == "project" and any(v.resolve(p.charter) is n for p in v.projects):
        return [measures_check(n, v)]
    return []


def accepted_checks(n: Note, v: Vault) -> list[Check]:
    # A design is accepted with its parts, so a comment in one of them is open for the design too.
    parts = [p for p in v.notes if n.type == "design" and p.type == "part" and p.status not in INACTIVE and any(v.resolve(t) is n for t in p.rels["parent"])]
    found = [read_comments(x, v) for x in (n, *parts)]
    where = lambda key: ", ".join(f"{len(f[key])} in [[{f['note']}]]" for f in found if f[key]) if parts else ""  # noqa: E731
    tell = lambda key, text: text + (f": {where(key)}" if where(key) else "")  # noqa: E731
    open_, unread = (sum(len(f[key]) for f in found) for key in ("comments", "answers"))
    unclosed = [f["note"] for f in found if f["unclosed"]]
    comments = f"a %% has no partner in {', '.join(unclosed)}, so its comments cannot be read" if unclosed else tell("comments", f"{open_} open comment(s)")
    return [
        *proposed_checks(n, v),
        Check("comments", FAIL if open_ or unclosed else PASS, comments),
        Check("answers", FAIL if unread else PASS, tell("answers", f"{unread} answer(s) that a person has not checked")),
        Check("losses", ASK, "does it replace, move, or remove something people use? Ask for a yes on each thing they lose, see move, or must redo", False),
        *type_checks(n, v),
    ]


def gate_checks(n: Note, to: str, v: Vault) -> list[Check]:
    if to == "proposed":
        return proposed_checks(n, v)
    if to == "accepted" or (to in FINISHED and n.status not in GATE_OPEN):  # done before it was accepted: a jump skips no check
        return accepted_checks(n, v)
    if to in REPLACED:
        by = [x.name for x in v.notes if any(v.resolve(t) is n for t in x.rels["supersedes"])]
        if by:
            return [Check("replaced-by", PASS, f"{', '.join(f'[[{b}]]' for b in by)} replaces it", False)]
        return [Check("replaced-by", ASK, "which note replaces it? No note names it in 'supersedes'", False)]
    return []  # nothing is checked on the way back, aside, or out


def status_skill(n: Note, v: Vault) -> str:
    """The skill that moves the status of ``n`` when it is not the review's to move; else ``""``."""
    if is_capability_part(n, v):
        return STATUS_SKILLS["capability"]
    return "ux-flow" if n.type == "part" and UX_NOTE.search(n.name) else STATUS_SKILLS.get(n.type, "")


def cmd_gate(v: Vault, a: argparse.Namespace) -> int:
    """The checks before a status change. It writes nothing: a person decides, and the skill writes."""
    n, to = v.resolve(a.note), a.to.strip().lower()
    if n is None:
        print(f"not found: {a.note}", file=sys.stderr)
        return 2
    skill = status_skill(n, v)
    allowed = [s for s in TYPE_STATUSES.get(n.type, SCHEMA["statuses"]) if s != n.status]
    why = ""
    if skill:
        why = f"{n.name} is moved by the skill {PLUGIN_NAME}:{skill}, which has its own checks"
    elif n.type not in TYPE_FOLDER:
        why = f"{n.rel} has the type '{n.type or 'none'}', which the schema does not list, so its checks are not known. Correct 'type' first"
    elif n.type in NO_SUMMARY_TYPES:
        why = f"{n.rel} is of type '{n.type or 'none'}', which has no status"
    elif n.rel in managed_paths(v):
        why = f"{n.rel} is managed: the plugin owns it, and the next update replaces it"
    elif to == n.status:
        why = f"{n.name} is already {to}"
    elif to not in allowed:
        why = f"'{to}' is not a status of a {n.type}. It can move to {', '.join(allowed)}"
    if why:
        print(f"error: {why}.", file=sys.stderr)
        return 2
    checks, version = gate_checks(n, to, v), file_hash(n.path.read_bytes())
    failed = [c for c in checks if c.result == FAIL]
    if a.json:
        print(json.dumps({"note": n.name, "type": n.type, "from": n.status, "to": to, "version": version, "failed": len(failed),
                          "record": review_record(n, v), "checks": [vars(c) for c in checks]}, indent=2, ensure_ascii=False))
        return 1 if failed else 0
    asked = sum(c.result == ASK for c in checks)
    print(f"{n.name}: {n.type}, {n.status} to {to}. " + (f"{len(failed)} failed, {asked} to ask, {len(checks) - len(failed) - asked} passed." if checks else "Nothing to check.") + f" Version {version}.")
    for c in checks:
        print(f"{c.result} | {c.id} | {c.text}" + (" | may be overruled, with a reason" if c.overrule and c.result != PASS else ""))
    return 1 if failed else 0


def named_notes(v: Vault, names: list[str]) -> list[Note] | None:
    """The notes with these names, or ``None`` (after saying which) when one is not in the vault."""
    found = [(name, v.resolve(name)) for name in names]
    missing = [name for name, n in found if n is None]
    if missing:
        print(f"not found: {missing[0]}", file=sys.stderr)
        return None
    return [n for _, n in found if n is not None]


def brief_heading(n: Note) -> str:
    if n.type != "risk":
        return f"## {n.name} ({n.type}, {n.status})"
    # An executive brief picks the high risks from this line.
    level = {k: " ".join(as_list(n.fm.get(k))) or "?" for k in ("likelihood", "impact")}
    return f"## {n.name} ({n.type}, {n.status}; likelihood {level['likelihood']}, impact {level['impact']})"


def cmd_brief(v: Vault, a: argparse.Namespace) -> int:
    # Named notes are shown whatever their status: the cheap way to read an impact list.
    notes = named_notes(v, a.note) if a.note else list(_filter(v, a.type, None, a.tag, frozenset() if a.all else INACTIVE))
    if notes is None:
        return 2
    for n in notes:
        bullets = n.tldr() if a.level >= 1 else []
        print("\n".join([brief_heading(n), n.summary or "(no summary)", *bullets, ""]))
    return 0


def avoid_words(v: Vault) -> dict[str, str]:
    """Word to avoid (lowercase) -> the term to use in its place.

    Only a live term counts: one that is ``dropped`` or ``superseded`` bans nothing, and
    replaces nothing. A live term that lists another under ``supersedes`` lifts that
    term's words, which is how a project term replaces a universal one.
    """
    live = [n for n in v.notes if n.type == "term" and n.status not in INACTIVE]
    superseded = (v.resolve(target) for n in live for target in n.rels["supersedes"])
    replaced = {old.name for old in superseded if old}
    return {w.lower(): n.name for n in live if n.name not in replaced for w in as_list(n.fm.get("avoid"))}


def cmd_lexcheck(v: Vault, a: argparse.Namespace) -> int:
    """Check any text file's prose against the lexicon's avoid lists (a draft, a message, a note)."""
    path = Path(a.file).expanduser()
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    _, body = parse_frontmatter(text)
    first_line = text.count("\n") - body.count("\n") + 1
    prose = without_code(body)
    terms = avoid_words(v)
    patterns = {w: word_pattern(w) for w in terms}
    hits = 0
    for number, line in enumerate(prose.split("\n"), start=first_line):
        found = [w for w in sorted(patterns) if patterns[w].search(line)]
        # "umbrella" inside "umbrella doc" is one thing to fix, not two.
        distinct = [w for w in found if not any(w != longer and w in longer and terms[w] == terms[longer] for longer in found)]
        hits += len(distinct)
        print("".join(f"{path.name}:{number}: uses '{w}'; lexicon says use [[{terms[w]}]]\n" for w in distinct), end="")
    print("No words to replace." if not hits else f"{hits} place(s) to fix.")
    return 0


# ---- lint: one small check per rule ---------------------------------------------
def is_legacy(n: Note) -> bool:
    """Copied from a legacy vault, which had no summaries: an owner writes one later."""
    return str(n.fm.get("legacy", "")).lower() == "true"


def rule_type(n: Note, v: Vault) -> str | None:
    """The type whose folder and statuses apply to ``n``: a part follows its parent's type.

    ``None`` when ``n`` follows a parent that does not resolve. Its folder and status cannot be
    judged then, and the missing or broken parent is the one error to report.
    """
    if n.type not in FOLLOWS_PARENT:
        return n.type
    parents = [p for p in (v.resolve(t) for t in n.rels["parent"]) if p and p.type in TYPE_FOLDER]
    return parents[0].type if parents else None


def in_folder(rel: str, folder: str) -> bool:
    return rel == folder or rel.startswith(folder + "/")


class Findings:
    """Errors and warnings, each from a rule in ``schema.json``.

    A rule names its level and ``since``, the schema version that added it (ADR-020). It applies
    only to a note stamped at or above ``since``, and below ``until`` when a later rule replaced it: a finished note keeps the stamp it finished under,
    and is judged by the rules of its day. A note with no stamp is judged as ``unstampedVersion``.
    """

    def __init__(self) -> None:
        self.errs: list[str] = []
        self.warns: list[str] = []

    def add(self, rid: str, n: Note | None, message: str) -> None:
        rule = RULES[rid]
        if n is not None and note_version(n) < version_tuple(rule["since"]):
            return
        if n is not None and rule.get("until") and note_version(n) >= version_tuple(rule["until"]):
            return  # a later rule took its place for notes made from then on
        (self.errs if rule["level"] == "error" else self.warns).append(message)


def note_version(n: Note) -> tuple[int, ...]:
    """The version whose rules judge ``n``: its stamp, else the later of ``unstampedVersion`` and its type's start.

    A note of a type added at 2.6.0 cannot predate 2.6.0, even when it was made by hand with no stamp.
    """
    if n.schema:
        return version_tuple(n.schema)
    return max(version_tuple(UNSTAMPED_VERSION), version_tuple(TYPE_SINCE.get(n.type, "0")))


def lint_type(n: Note, v: Vault, f: Findings) -> None:
    if not n.type:
        f.add("type-missing", n, f"{n.rel}: missing type")
    elif n.type not in TYPE_FOLDER:
        f.add("type-unknown", n, f"{n.rel}: unknown type '{n.type}'")
    elif (kind := rule_type(n, v)) and not in_folder(n.rel, TYPE_FOLDER[kind]):
        f.add("type-folder", n, f"{n.rel}: type '{n.type}' belongs in {TYPE_FOLDER[kind]}/")


def lint_properties(n: Note, v: Vault, f: Findings) -> None:
    """The rules a type adds: properties an open note must fill, allowed values, and dates."""
    kind = rule_type(n, v)
    missing = [key for key in REQUIRED_WHEN_OPEN.get(kind, []) if n.status in GATE_OPEN and not as_list(n.fm.get(key))]
    for key in missing:
        f.add("owner-when-open", n, f"{n.rel}: a {n.status} {n.type} needs '{key}'")
    for key, allowed in ALLOWED_VALUES.get(n.type, {}).items():
        value = " ".join(as_list(n.fm.get(key)))
        if not value and key not in TYPE_REQUIRED.get(n.type, ()):  # an optional property may be left out
            continue
        if value not in allowed:
            f.add("allowed-value", n, f"{n.rel}: {key} '{value}' not in {allowed}")
    verified = " ".join(as_list(n.fm.get("verified")))
    if verified and not ISO_DATE.match(verified):
        f.add("verified-date", n, f"{n.rel}: verified '{verified}' is not a date (YYYY-MM-DD)")


def lint_status_and_summary(n: Note, v: Vault, f: Findings) -> None:
    if n.type in NO_SUMMARY_TYPES:
        return
    kind = rule_type(n, v)
    allowed = TYPE_STATUSES.get(kind, SCHEMA["statuses"])
    if kind and n.status not in allowed:
        f.add("status-in-list", n, f"{n.rel}: status '{n.status}' not in {allowed}")
    words = len(n.summary.split())
    if words > SUMMARY_MAX_WORDS:
        f.add("summary-length", n, f"{n.rel}: summary {words} words (max {SUMMARY_MAX_WORDS})")
    if n.summary:
        return
    if is_legacy(n):
        f.add("summary-owed", n, f"{n.rel}: legacy note has no summary yet; write one, then remove 'legacy: true'")
    else:
        f.add("summary-missing", n, f"{n.rel}: missing summary")


def lint_links(n: Note, v: Vault, f: Findings) -> None:
    typed = ((rel, target) for rel, targets in n.rels.items() for target in targets)
    for rel, target in typed:
        if not v.resolve(target):
            f.add("link-broken", n, f"{n.rel}: {rel} -> [[{target}]] not found")
        elif "/" in target:
            f.add("link-path", n, f"{n.rel}: {rel} -> [[{target}]] uses a path; link by note name")
    for target in n.body_links:
        view = target.endswith(".base") and (v.root / VIEWS_FOLDER / target).is_file()  # an embedded view, by its file name
        if not v.resolve(target) and not (v.root / target).exists() and not view:
            f.add("body-link-broken", n, f"{n.rel}: body link [[{target}]] not found")
        elif "/" in target and not target.startswith("90-views/"):
            f.add("body-link-path", n, f"{n.rel}: body link [[{target}]] uses a path; link by note name")


def lint_tags(n: Note, areas: set[str], f: Findings) -> None:
    if any(t.startswith("status/") for t in n.tags):
        f.add("status-tag", n, f"{n.rel}: status tag found; status is a property only")
    for t in (t for t in n.tags if areas and not t.startswith("status/") and t not in areas):
        f.add("tag-area", n, f"{n.rel}: tag '{t}' is not an area in {VAULT_JSON}")


def lint_body(n: Note, avoid: dict[str, str], patterns: dict[str, re.Pattern], f: Findings) -> None:
    budget = WORD_BUDGET.get(n.type)
    if budget and n.words > budget:
        f.add("word-budget", n, f"{n.rel}: {n.words} words (budget {budget}); split into parts")
    if n.type not in NO_SUMMARY_TYPES and STATUS_LINE.search(n.prose):
        f.add("status-line", n, f"{n.rel}: '**Status:**' line; status is a property only")
    if n.type not in {"log", "inbox"} and "~~" in n.prose:
        f.add("strikethrough", n, f"{n.rel}: strikethrough; put history in the log, keep the note current")
    for w in (w for w in avoid if n.type != "term" and patterns[w].search(n.prose)):
        f.add("avoided-word", n, f"{n.rel}: uses '{w}'; lexicon says use [[{avoid[w]}]]")
    prose = without_code(n.body, keep_place=True)  # taking code out could join two % signs
    markers = [] if n.type in NO_COMMENT_TYPES else REVIEW_COMMENT.findall(prose)
    answers = sum(bool(ANSWER_MARKER.match(m)) for m in markers)
    comments = len(markers) - answers
    if answers:
        f.add("answer-to-check", n, f"{n.rel}: {answers} answer(s) to check (%% ANSWERED: ... %%); read each one, then remove its marker")
    if comments:
        f.add("review-comment", n, f"{n.rel}: {comments} unprocessed review comment(s) (%% ... %%); run axiom-design:note-review")
    if n.type not in NO_COMMENT_TYPES and prose.count("%%") % 2:
        f.add("unclosed-comment", n, f"{n.rel}: unclosed %% comment; the rest of the note is hidden in Obsidian")


def lint_names(n: Note, f: Findings) -> None:
    """Schema section 2: no dates in names; a hub's folder holds the hub, its parts, and its log."""
    if DATED_NAME.match(n.name):
        f.add("dated-name", n, f"{n.rel}: date in the name; 'created' holds the date")
    hub_folders = [TYPE_FOLDER[t] for t in HUB_TYPES if in_folder(n.rel, TYPE_FOLDER[t])]
    if not hub_folders:
        return
    parts = n.rel.removeprefix(hub_folders[0] + "/").split("/")
    if len(parts) < 2:
        return
    folder = parts[0]
    if n.type in HUB_TYPES and n.name != folder:
        f.add("hub-name", n, f"{n.rel}: the hub is named after its folder ({folder}.md)")
    elif n.type == "log" and n.name != f"{folder}.log":
        f.add("log-name", n, f"{n.rel}: the log is named {folder}.log.md")
    elif n.type == "part" and not n.name.startswith(f"{folder}."):
        f.add("part-name", n, f"{n.rel}: a part is named {folder}.{{part-slug}}.md")


def section(n: Note, heading: str) -> str:
    """The text under ``## {heading}``, up to the next ``##`` heading; empty when there is none."""
    m = re.search(rf"^## {re.escape(heading)}\s*\n(.*?)(?=^## |\Z)", n.body, re.S | re.M)
    return m.group(1) if m else ""


def tasks_by_change(v: Vault) -> dict[str, list[Note]]:
    """Change name -> its task notes, in ``order``."""
    out: dict[str, list[Note]] = {}
    for n in v.notes:
        if n.type != "task":
            continue
        for parent in (v.resolve(t) for t in n.rels["parent"]):
            if parent and parent.type == "change":
                out.setdefault(parent.name, []).append(n)
    for kids in out.values():
        kids.sort(key=task_order)
    return out


def task_order(n: Note) -> tuple[int, str]:
    text = " ".join(as_list(n.fm.get("order"))).strip()
    return (int(text) if text.isdigit() else 10**6, n.name)


CHECKED_BOX = re.compile(r"^\s*- \[[ xX]\] \S", re.M)


def lint_change(n: Note, v: Vault, tasks: dict[str, list[Note]], f: Findings) -> None:
    """ADR-012 and ADR-016: a change is one pull request, with a note per task. From 2.9.0 it names any note it alters, or none (ADR-023)."""
    stories = as_list(n.fm.get("ado"))
    if len(stories) > 1:
        f.add("change-one-story", n, f"{n.rel}: a change has one ADO story; it lists {len(stories)} ({', '.join(stories)})")
    if n.status in CHANGE_CLOSED:
        f.add("change-close-not-yet", n, f"{n.rel}: a change becomes {n.status} only through its close, which this plugin version does not have; set its earlier status back")
        lint_closed_change(n, v, tasks, f)
    if n.status in CLOSED:
        return
    if not n.rels["changes"]:
        f.add("change-names-parts", n, f"{n.rel}: names no part in 'changes'; list the parts this change will alter")
    if not any("outcome" in line.lower() for line in n.tldr()):
        f.add("change-outcome", n, f"{n.rel}: no outcome in the TL;DR; say in one sentence what the change delivers")
    if not CHECKED_BOX.search(section(n, "Acceptance")):
        f.add("change-outcome", n, f"{n.rel}: no check in Acceptance; add one that can be run or repeated")
    if n.status in GATE_OPEN:
        headings = [line for line in section(n, "Delta").splitlines() if line.startswith("#")]
        for target in n.rels["changes"]:
            if not any(target.lower() in h.lower() for h in headings):
                f.add("change-delta", n, f"{n.rel}: no Delta heading for [[{target}]]; say what that note will say after the merge")
    kids = tasks.get(n.name, [])
    live = [k for k in kids if k.status not in INACTIVE]
    counts = {"tasks_done": sum(k.status in TASK_DONE for k in live), "tasks_total": len(live)}
    for key, want in counts.items():
        have = " ".join(as_list(n.fm.get(key))).strip()
        if have and have != str(want):
            f.add("change-task-counts", n, f"{n.rel}: {key} is {have}, but the task notes give {want}; run vault.py tasks and set it")
    orders: dict[int, list[str]] = {}
    for k in kids:
        if task_order(k)[0] < 10**6:
            orders.setdefault(task_order(k)[0], []).append(k.name)
    for order, names in sorted(orders.items()):
        if len(names) > 1:
            f.add("task-order-unique", n, f"{n.rel}: {len(names)} tasks share order {order} ({', '.join(names)}); give each its own")
    if kids and (faults := table_faults(n, kids, v)):
        f.add("change-task-table", n, f"{n.rel}: the task table differs from the task notes ({'; '.join(faults)}); write the table that vault.py tasks {n.name} --table prints")
    doing = [k.name for k in kids if k.status == TASK_DOING]
    if len(doing) > 1:
        f.add("change-one-doing", n, f"{n.rel}: {len(doing)} tasks are {TASK_DOING} ({', '.join(doing)}); work one at a time, or say why in the session")


CLOSE_QUESTION = re.compile(r"^\s*(\d)\.\s*\*\*(.+?\?)\*\*[ \t]*(.*)$", re.M)


def close_answers(n: Note) -> dict[str, str]:
    """Question -> its written answer, from the change's ``## Close`` section."""
    text = section(n, "Close")
    found = list(CLOSE_QUESTION.finditer(text))
    out = {}
    for i, m in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        out[m.group(2)] = (m.group(3) + text[m.end():end]).strip()
    return out


def prop(n: Note, key: str) -> str:
    return " ".join(as_list(n.fm.get(key))).strip()


def lint_closed_change(n: Note, v: Vault, tasks: dict[str, list[Note]], f: Findings) -> None:
    """``vault-v3.close``: a change is closed only when its close was applied. These rules start at 2.7.0."""
    if not n.rels["changes"]:
        f.add("close-names-parts", n, f"{n.rel}: a {n.status} change names the parts it altered in 'changes'")
    closed_on = prop(n, "closed_on")
    for target in n.rels["changes"]:
        part = v.resolve(target)
        if not is_capability_part(part, v):  # a requirement or a design part has no verified date
            continue
        verified = prop(part, "verified")
        if not verified or not closed_on or verified < closed_on:
            f.add("close-part-verified", n, f"{n.rel}: [[{target}]] verified {verified or 'never'}, before closed_on {closed_on or '(empty)'}; apply the close to it")
    answers = close_answers(n)
    if len(answers) < 3 or not all(answers.values()):
        missing = len([a for a in answers.values() if not a]) + max(0, 3 - len(answers))
        f.add("close-answers", n, f"{n.rel}: {missing} of the three questions under Close have no answer; \"Nothing\" is an answer, written")
    if not any(r.type == "release" and any(v.resolve(t) is n for t in r.rels["parent"]) for r in v.notes):
        f.add("close-release", n, f"{n.rel}: no release note names it as parent; run vault.py close {n.name} --release")
    if not prop(n, "merged_by") and prop(n, "closes_by") != "approval":
        f.add("close-merged", n, f"{n.rel}: no merged_by; read it from the merged PR, or set closes_by: approval for a change with no code")
    approved = as_list(n.fm.get("approved_by"))
    if not approved:
        f.add("close-approved", n, f"{n.rel}: no approved_by; record who explicitly approved the change")
    open_tasks = [k.name for k in tasks.get(n.name, []) if k.status not in CLOSED]
    if open_tasks:
        f.add("close-open-task", n, f"{n.rel}: {len(open_tasks)} task(s) still open ({', '.join(open_tasks)})")
    author = person_words(prop(n, "owner"))
    project = v.project_of(n)
    if not author or (project is not None and project.self_approval):
        return
    if any(same_person(author, person_words(approver)) for approver in approved):
        f.add("close-approver-author", n, f"{n.rel}: approved by its own author ({prop(n, 'owner')}); {self_approval_off(project)}")


def self_approval_off(project: Project | None) -> str:
    """Why an author may not approve their own change."""
    if project is None:
        return "its repo is in no project of this vault, so no allowSelfApproval applies"
    return f"project '{project.name}' has not enabled allowSelfApproval" if project.listed else "this vault has not enabled allowSelfApproval"


def is_capability_part(n: Note | None, v: Vault) -> bool:
    """A part whose hub is a capability: the only note the close stamps with ``verified``."""
    return n is not None and n.type == "part" and any((h := v.resolve(t)) is not None and h.type == "capability" for t in n.rels["parent"])


def person_words(value: str) -> list[str]:
    """Read a person's name from plain text or a wiki link target."""
    name = value.split(" (", 1)[0].strip()
    if name.startswith("[[") and name.endswith("]]"):
        target = name[2:-2].split("|", 1)[0]
        name = target.split("#", 1)[-1].rsplit("/", 1)[-1]
    return name.casefold().split()


def same_person(a: list[str], b: list[str]) -> bool:
    """Whole words: the shorter name is the start of the longer one ("Alex" and "Alex Kim", not "Ana" and "Anabel")."""
    short, long_ = sorted((a, b), key=len)
    return bool(short) and long_[: len(short)] == short


def lint_release(n: Note, v: Vault, f: Findings) -> None:
    for change in (c for c in (v.resolve(t) for t in n.rels["parent"]) if c and c.type == "change"):
        if n.path.parent != change.path.parent:
            f.add("release-beside-change", n, f"{n.rel}: a release note sits in its change's folder, {change.path.parent.relative_to(v.root).as_posix()}/")
    parents = [v.resolve(t) for t in n.rels["parent"]]
    if not parents or any(p is not None and p.type != "change" for p in parents):
        f.add("release-parent", n, f"{n.rel}: a release note names its change in 'parent'")


def epic_status(changes: list[Note]) -> str:
    """ADR-026: the status an epic takes from the statuses of its changes. An epic with no change is proposed."""
    have = {c.status for c in changes}
    if have and have <= {EPIC_DROPPED}:
        return EPIC_DROPPED
    if have and have <= {EPIC_CLOSED, EPIC_DROPPED}:
        return EPIC_CLOSED
    if have & {EPIC_STARTED, EPIC_CLOSED}:
        return EPIC_STARTED
    if EPIC_READY in have:
        return EPIC_READY
    return EPIC_PROPOSED


def linked(n: Note, v: Vault, rel: str) -> list[Note]:
    """The notes ``n`` names in ``rel`` that exist; a broken link is reported by the link rule."""
    return [found for found in (v.resolve(t) for t in n.rels.get(rel, [])) if found is not None]


def lint_work_links(n: Note, v: Vault, children: dict[str, list[Note]], f: Findings) -> None:
    """ADR-025: a change or an epic names its design in ``parent``, and a change its epic in ``epic``.

    ADR-028: two changes of one design never share an ``order``, because it names them (``C3``).
    """
    for parent in linked(n, v, "parent"):
        if parent.type != "design":
            f.add("work-parent", n, f"{n.rel}: 'parent' names [[{parent.name}]], a {parent.type or 'note with no type'}; a change or an epic names its design in 'parent'")
    if n.type != "change":
        return
    designs = {p.name for p in linked(n, v, "parent") if p.type == "design"}
    for epic in linked(n, v, "epic"):
        if epic.type != "epic":
            f.add("change-epic", n, f"{n.rel}: 'epic' names [[{epic.name}]], a {epic.type or 'note with no type'}; it names an epic note")
            continue
        under = {p.name for p in linked(epic, v, "parent") if p.type == "design"}
        if designs and under and not designs & under:
            f.add("change-epic-design", n, f"{n.rel}: its epic [[{epic.name}]] is under [[{min(under)}]], but the change is under [[{min(designs)}]]; an epic is one goal under one design")
    order = task_order(n)[0]
    if order == 10**6 or n.status in CLOSED:
        return
    for design in (p for p in linked(n, v, "parent") if p.type == "design"):
        same = [c.name for c in children.get(design.name, []) if c is not n and c.type == "change" and task_order(c)[0] == order]
        if same:
            f.add("change-order-unique", n, f"{n.rel}: shares order {order} with {', '.join(same)} under [[{design.name}]]; give each change of a design its own order")


def lint_epic(n: Note, v: Vault, members: dict[str, list[Note]], f: Findings) -> None:
    """ADR-026: nobody sets an epic's status; it follows its changes, and lint warns when the two differ."""
    changes = [c for c in members.get(n.name, []) if c.type == "change"]
    want = epic_status(changes)
    if n.status != want:
        why = f"its {len(changes)} change(s) are {', '.join(sorted({c.status for c in changes}))}" if changes else "it has no change yet"
        f.add("epic-status", n, f"{n.rel}: is {n.status}, but {why}, which gives {want}; set it to {want}")


CHANGES_FOR_YOU = re.compile(r"^## What changes for you\s*$", re.M)
EMPTY_PROMPT = re.compile(r"-\s*[^:]*:\s*")  # a template line such as "- Who notices:" with nothing after it


def lint_decision(n: Note, f: Findings) -> None:
    """agreement-shows-losses: an accepted decision says what changes for people. Only one made with the section is checked."""
    if n.status not in GATE_OPEN or not CHANGES_FOR_YOU.search(n.body):
        return
    said = [line for line in section(n, "What changes for you").splitlines() if line.strip() and not EMPTY_PROMPT.fullmatch(line.strip())]
    if not said:
        f.add("decision-changes-for-you", n, f"{n.rel}: 'What changes for you' is empty; say who notices, what they lose or see move, and what they must redo, or \"nothing\"")


def lint_task(n: Note, v: Vault, f: Findings) -> None:
    parents = [v.resolve(t) for t in n.rels["parent"]]
    if not parents or any(p is not None and p.type != "change" for p in parents):
        f.add("task-parent", n, f"{n.rel}: a task's parent is its change")
    change = next((p for p in parents if p is not None), None)
    by_approval = change is not None and str(change.fm.get("closes_by", "")) == "approval"
    if n.status in TASK_DONE and not as_list(n.fm.get("commit")) and not by_approval:
        f.add("task-commit", n, f"{n.rel}: a {n.status} task names its commit, or the evidence when it made none")
    origin = " ".join(as_list(n.fm.get("origin"))).strip()
    if not origin:
        f.add("task-origin", n, f"{n.rel}: names no origin ({', '.join(TASK_ORIGINS)})")
    elif origin not in TASK_ORIGINS:
        f.add("task-origin-value", n, f"{n.rel}: origin '{origin}' not in {TASK_ORIGINS}")
    if task_order(n)[0] == 10**6:
        f.add("task-order", n, f"{n.rel}: no whole-number 'order'; tasks run from the lowest")
    lint_task_needs(n, v, change, f)


def task_needs(n: Note, v: Vault) -> list[Note]:
    """The notes a task names in ``depends_on`` that exist; a broken link is reported by the link rule."""
    return [need for need in (v.resolve(t) for t in n.rels["depends_on"]) if need is not None]


def lint_task_needs(n: Note, v: Vault, change: Note | None, f: Findings) -> None:
    """ADR-027: a task names the tasks of its change it needs, each with a lower order, and starts when they are finished."""
    started = n.status == TASK_DOING or n.status in TASK_DONE
    for need in task_needs(n, v):
        if need.type != "task" or change is None or not any(v.resolve(t) is change for t in need.rels["parent"]):
            f.add("task-need-unknown", n, f"{n.rel}: needs [[{need.name}]], which is not a task of the same change")
            continue
        if task_order(need)[0] >= task_order(n)[0]:
            f.add("task-need-order", n, f"{n.rel}: needs {task_label(need, change)}, whose order is not lower; a task needs only tasks before it, so needs cannot form a circle")
        elif started and need.status not in TASK_DONE and need.status not in INACTIVE:
            f.add("task-need-not-done", n, f"{n.rel}: is {n.status}, but {task_label(need, change)}, which it needs, is {need.status}")


def lint_managed(v: Vault, config: dict, warns: list[str]) -> None:
    """ADR-003: managed files are the plugin's. Warn when one was edited or removed by hand."""
    version = str(config.get("schemaVersion", ""))
    if version_tuple(version) > version_tuple(SCHEMA_VERSION):
        warns.append(
            f"{VAULT_JSON}: schema {version} is newer than this vault.py ({SCHEMA_VERSION}); "
            f"update the {PLUGIN_NAME} plugin. Do not run vault-update with this copy"
        )
    elif version and version != SCHEMA_VERSION:
        warns.append(f"{VAULT_JSON}: schema {version}, but this vault.py is {SCHEMA_VERSION}; run vault-update")
    for rel, digest in sorted(((config.get("managed") or {}).get("files") or {}).items()):
        path = v.root / rel
        if not path.is_file():
            warns.append(f"{rel}: managed file is missing; run vault-update")
        elif file_hash(path.read_bytes()) != digest:
            warns.append(f"{rel}: managed file was edited by hand; vault-update will overwrite it")


def lint_repo(n: Note, v: Vault, f: Findings) -> None:
    """From 2.14.0 a change names the one repo it merges in, and its pull request is there."""
    repo, known = prop(n, "repo"), ", ".join(sorted(v.repos))
    if not repo:
        if len(v.repos) > 1 and n.status in CHANGE_CLOSED:
            f.add("close-repo", n, f"{n.rel}: names no repo; set 'repo' to the one it merged in ({known})")
        elif len(v.repos) > 1 and n.status not in CLOSED:
            f.add("change-repo", n, f"{n.rel}: names no repo, and this vault has {len(v.repos)}; set 'repo' to one of {known}")
        if len(v.repos) != 1:
            return
        repo = known  # the only one it can be, so its pull request is still checked
    if repo not in v.repos:
        f.add("change-repo-unknown", n, f"{n.rel}: repo '{repo}' is not in {VAULT_JSON}, which lists {known or 'no repo'}")
        return
    want, have = repo_address(v.repos[repo]), repo_address(prop(n, "pr"))
    if want and have and want != have:
        f.add("change-pr-repo", n, f"{n.rel}: its pull request is in {have}, but its repo '{repo}' is {want}; correct 'pr' or 'repo'")


def lint_note_projects(n: Note, v: Vault, f: Findings) -> None:
    """From 2.14.0 a rule, a design, or a decision may name the projects it covers."""
    known = {p.name for p in v.projects if p.name}
    for name in as_list(n.fm.get("projects")):
        if name not in known:
            f.add("project-unknown", n, f"{n.rel}: project '{name}' is not in {VAULT_JSON}, which lists {', '.join(sorted(known)) or 'no project'}")


def lint_projects(v: Vault, config: dict, f: Findings) -> None:
    """The project list in the settings (schema section 9). A vault with no list has nothing to check here."""
    if not has_project_list(config):
        return
    for key in (k for k in PROJECT_KEYS if k in config):
        f.add("project-old-key", None, f"{VAULT_JSON}: '{key}' at the top is ignored, because the vault has a project list; move it into its project's entry")
    for fault in list_faults(v.projects):
        f.add("project-settings", None, f"{VAULT_JSON}: {fault}")
    for p in v.projects:
        if not p.charter:
            f.add("project-charter", None, f"{VAULT_JSON}: project '{p.name}' names no charter; name its charter note")
        elif v.resolve(p.charter) is None:
            f.add("project-charter", None, f"{VAULT_JSON}: the charter of project '{p.name}', [[{p.charter}]], was not found")


def cmd_lint(v: Vault, a: argparse.Namespace | None) -> int:
    f = Findings()
    f.errs.extend(f"duplicate note name: {d} (wikilinks become ambiguous)" for d in v.dupes)
    config = v.config()
    areas = {f"area/{x}" for x in config.get("areas") or []}
    avoid = avoid_words(v)
    patterns = {w: word_pattern(w) for w in avoid}
    tasks = tasks_by_change(v)
    children, members = citers(v, "parent"), citers(v, "epic")
    for n in v.notes:
        if n.type in {"change", "epic"}:
            lint_work_links(n, v, children, f)
        if n.type == "change":
            lint_change(n, v, tasks, f)
            lint_repo(n, v, f)
        elif n.type == "epic":
            lint_epic(n, v, members, f)
        elif n.type == "task":
            lint_task(n, v, f)
        elif n.type == "release":
            lint_release(n, v, f)
        elif n.type == "decision":
            lint_decision(n, f)
        for e in as_list(n.fm.get("_yaml_errors")):
            f.add("yaml", n, f"{n.rel}: invalid YAML, {e} (Obsidian can't read the properties)")
        lint_type(n, v, f)
        lint_status_and_summary(n, v, f)
        lint_properties(n, v, f)
        lint_note_projects(n, v, f)
        if n.type == "part" and not n.rels["parent"]:
            f.add("part-parent", n, f"{n.rel}: part has no parent")
        lint_links(n, v, f)
        lint_tags(n, areas, f)
        lint_body(n, avoid, patterns, f)
        lint_names(n, f)
    lint_projects(v, config, f)
    lint_managed(v, config, f.warns)
    errs, warns = f.errs, f.warns
    print("".join(f"ERROR {e}\n" for e in errs) + "".join(f"WARN  {w}\n" for w in warns), end="")
    print(f"{len(v.notes)} notes, {len(errs)} errors, {len(warns)} warnings")
    return 1 if errs else 0


def cmd_stats(v: Vault, a: argparse.Namespace) -> int:
    total = sum(n.chars for n in v.notes)
    index = sum(len(f"{n.name} | {n.type} | {n.status} | {n.summary}\n") for n in v.notes)
    print(f"notes: {len(v.notes)}")
    print(f"full read: ~{total // 4:,} tokens")
    print(f"index read: ~{index // 4:,} tokens")
    big = sorted(v.notes, key=lambda n: -n.chars)[:5]
    for n in big:
        print(f"  largest: {n.rel} ~{n.chars // 4:,} tokens")
    return 0


# ---- stale: notes whose status looks wrong (read-only) ---------------------------
STALE_SKIP_TYPES = {"inbox", "log", "project"}  # raw capture, history, and the charter need no inbound link


def inbound(v: Vault) -> dict[str, set[str]]:
    """Note name -> the names of the notes that link to it, by any property or in the body."""
    links: dict[str, set[str]] = {}
    for n in v.notes:
        targets = [t for rel in RELATIONS for t in n.rels[rel]] + n.body_links
        for found in (v.resolve(t) for t in targets):
            if found and found is not n:
                links.setdefault(found.name, set()).add(n.name)
    return links


def citers(v: Vault, rel: str) -> dict[str, list[Note]]:
    """Note name -> the notes that name it in ``rel``."""
    out: dict[str, list[Note]] = {}
    for n in v.notes:
        for found in (v.resolve(t) for t in n.rels.get(rel, [])):
            if found:
                out.setdefault(found.name, []).append(n)
    return out


def term_used(v: Vault, term: Note, linked: set[str]) -> bool:
    if linked:
        return True
    patterns = [word_pattern(x) for x in {term.name, *term.aliases}]
    return any(n is not term and any(p.search(n.prose) for p in patterns) for n in v.notes)


def parts_ended(kids: list[Note]) -> str:
    """Why a design's work ended, and the status it likely needs: "its 1 part is dropped (likely dropped)".

    Any part that shipped means the design's work shipped: ``done``. Parts that all closed
    without shipping (dropped or superseded) mean the design was ``dropped``.
    """
    statuses = sorted({p.status for p in kids})
    state = statuses[0] if len(statuses) == 1 else "closed"
    count = "its 1 part is" if len(kids) == 1 else f"all {len(kids)} parts are"
    likely = SHIPPED if any(p.status in FINISHED for p in kids) else GIVEN_UP
    return f"{count} {state} (likely {likely})"


def managed_paths(v: Vault) -> set[str]:
    """The vault paths the plugin owns: an update replaces them, so nothing else edits them."""
    return set(((v.config().get("managed") or {}).get("files") or {}))


def template_lag(n: Note) -> tuple[tuple[int, ...], str] | None:
    """``(stamp, version)`` when ``n`` was made from an older template than its type's; else ``None``.

    A note with no stamp gives ``()``, which is older than every version (ADR-018).
    """
    want = TEMPLATE_VERSION.get(n.type)
    have = version_tuple(n.schema) if n.schema else ()
    return (have, want) if want and have < version_tuple(want) else None


def stale_findings(v: Vault) -> list[tuple[Note, str, str]]:
    """Each finding is (note, check, reason). The order follows the note list."""
    links, decided, superseders = inbound(v), citers(v, "decided_by"), citers(v, "supersedes")
    cited = {name for rel in ("decided_by", "depends_on", "supersedes") for name in citers(v, rel)}
    parts = citers(v, "parent")
    managed = managed_paths(v)
    found: list[tuple[Note, str, str]] = []
    for n in v.notes:
        lag = template_lag(n) if n.schema and n.rel not in managed and n.status not in CLOSED else None
        if lag:
            found.append((n, "old template", f"made from the {n.schema} template; the {n.type} template is now {lag[1]}; run vault.py migrate"))
        if n.type in STALE_SKIP_TYPES:
            continue
        if n.status in REPLACED and n.name not in superseders:
            found.append((n, "no successor", f"{n.status}, but no note lists it in supersedes"))
        if n.status in INACTIVE:
            continue
        shipped = [c for c in decided.get(n.name, []) if c.status in FINISHED]
        if n.type == "decision" and n.status in UNAGREED and shipped:
            found.append((n, "agreed in practice", f"still {n.status}, but {shipped[0].name} is {shipped[0].status} and follows it"))
        kids = [p for p in parts.get(n.name, []) if p.type == "part"]
        if n.type == "design" and n.status not in CLOSED and kids and all(p.status in CLOSED for p in kids):
            found.append((n, "work ended", f"still {n.status}, but {parts_ended(kids)}"))
        if n.type == "design" and n.status not in CLOSED and not n.rels["implements"]:
            found.append((n, "no implements", "names no requirement or principle it meets"))
        if n.type == "decision" and n.status not in CLOSED and n.name not in cited:
            found.append((n, "uncited decision", "no note follows it, depends on it, or supersedes it"))
        if n.type == "term":
            if str(n.fm.get("scope", "")) != "universal" and not term_used(v, n, links.get(n.name, set())):
                found.append((n, "unused term", "no note uses the word or links the term"))
        elif n.name not in links and n.type != "decision":
            found.append((n, "no inbound link", "nothing links to it"))
    return found


def age_days(n: Note, today: dt.date) -> int:
    return max(0, (today - dt.date.fromtimestamp(n.path.stat().st_mtime)).days)


def cmd_stale(v: Vault, a: argparse.Namespace) -> int:
    """List notes whose status looks wrong, with the reason. Changes nothing."""
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    found = stale_findings(v)
    for n, check, reason in found:
        days = age_days(n, today)
        print(f"{n.name} | {n.type} | {n.status} | {check} | {reason} | edited {days} day{'s' if days != 1 else ''} ago")
    managed = managed_paths(v)
    unstamped = [n for n in v.notes if not n.schema and n.rel not in managed and n.status not in CLOSED and template_lag(n)]
    if unstamped:  # listed once, not note by note: the first migrate stamps them all
        print(f"{len(unstamped)} note(s) have no schema stamp | run vault.py migrate --dry-run, then vault.py migrate")
    print(f"{len(found)} finding(s). Nothing was changed.")
    return 0


# ---- migrate: bring notes up to their template's shape (ADR-018) ------------------
def set_property(text: str, key: str, value: str) -> str:
    """``text`` with ``key: value`` in its properties: replaced when there, else added after ``type``."""
    end = text.find("\n---", 3)
    head, rest = text[:end], text[end:]
    line = f"{key}: {value}".rstrip()
    found = re.search(rf"(?m)^{re.escape(key)}:.*$", head)
    if found:
        return head[: found.start()] + line + head[found.end():] + rest
    typed = re.search(r"(?m)^type:.*$", head)
    at = typed.end() if typed else len(head)
    return head[:at] + "\n" + line + head[at:] + rest


def add_if_missing(key: str, value: str = ""):
    """A migration step that adds ``key`` to a note that does not have it."""
    def step(n: Note, text: str) -> str:
        return text if key in n.fm else set_property(text, key, value)
    step.__doc__ = f"adds {key}"
    return step


def add_section(heading: str, text: str):
    """A migration step that appends a ``## heading`` section to a note that has none."""
    def step(n: Note, note_text: str) -> str:
        if re.search(rf"(?m)^## {re.escape(heading)}\s*$", note_text):
            return note_text
        return note_text.rstrip("\n") + f"\n\n## {heading}\n{text}\n"
    step.__doc__ = f"adds the {heading} section"
    return step


# (version, type, step). Each plugin release that changes a template adds its step here,
# with a test. The stamp itself is set after the steps, so a step never writes it.
MIGRATIONS = [
    ("2.5.0", "part", add_if_missing("verified")),
    ("2.7.0", "change", add_if_missing("closed_on")),
    ("2.7.0", "change", add_if_missing("merged_by")),
    ("2.7.0", "change", add_if_missing("approved_by")),
    ("2.7.0", "change", add_if_missing("confirmed_by")),
    ("2.7.0", "change", add_if_missing("close_draft")),
    ("2.11.0", "task", add_if_missing("depends_on", "[]")),
    ("2.12.0", "change", add_if_missing("parent")),
    ("2.12.0", "change", add_if_missing("order")),
    ("2.12.0", "change", add_if_missing("epic")),
    ("2.12.0", "design", add_section("Work", "The changes that name this design in `parent`, grouped by epic. This table is live; nobody edits it.\n\n![[design-work.base]]")),
    ("2.14.0", "change", add_if_missing("repo")),
    ("2.14.0", "task", add_if_missing("built_with")),
    ("2.14.0", "requirement", add_if_missing("projects", "[]")),
    ("2.14.0", "principle", add_if_missing("projects", "[]")),
    ("2.14.0", "design", add_if_missing("projects", "[]")),
    ("2.14.0", "decision", add_if_missing("projects", "[]")),
]


def migration_plan(n: Note) -> tuple[str, list] | None:
    """``(version, steps)`` for an open note below its type's template version, else ``None``.

    A finished note keeps the stamp it finished under (ADR-020), so it is never brought forward.
    """
    lag = template_lag(n)
    if not lag or not n.fm or n.status in CLOSED:
        return None
    have, want = lag
    steps = [step for version, kind, step in MIGRATIONS if kind == n.type and have < version_tuple(version) <= version_tuple(want)]
    return want, steps


# A type whose meaning changed (ADR-020). Its notes still sit outside the type's folder: each is
# moved there, and its status mapped. An open note is rewritten into the new shape and stamped;
# a finished one keeps its body and its stamp, which still names the shape it has.
TYPE_MOVES = list(SCHEMA.get("typeMoves", []))
FOLDER_MOVES = list(SCHEMA.get("folderMoves", []))


JUNK_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}  # made by the operating system; never moved, deleted with their folder


def folder_destination(v: Vault, path: Path) -> Path:
    """Where ``path`` lands after the folder moves that keep a subpath; ``path`` itself when none applies."""
    rel = path.relative_to(v.root).as_posix()
    for move in FOLDER_MOVES:
        if not move.get("intoParent") and in_folder(rel, move["from"]):
            return v.root / move["to"] / path.relative_to(v.root / move["from"])
    return path


def held_folders(v: Vault) -> dict[Path, Note]:
    """The folder of each hub in a moved folder whose new place is taken: the hub is skipped, so all it holds stays."""
    held = {}
    for n in v.notes:
        lands = folder_destination(v, n.path)
        if n.type in HUB_TYPES and lands != n.path and lands.exists():
            held[n.path.parent] = n
    return held


def folder_move_target(v: Vault, move: dict, path: Path, notes: dict[Path, Note], held: dict[Path, Note]) -> tuple[Path | None, str]:
    """``(target, "")`` for a file under a moved folder, or ``(None, why)`` when a person must place it."""
    src, dst = v.root / move["from"], v.root / move["to"]
    hub = next((h for d, h in held.items() if path.parent == d or d in path.parents), None)
    if hub is not None and hub.path != path:
        return None, f"its {hub.type} stays in {hub.path.parent.relative_to(v.root).as_posix()}/"
    note = notes.get(path)
    if path.suffix == ".md" and (note is None or not note.type):
        return None, "not a typed note"
    follows = (SCHEMA["types"].get(note.type) or {}).get("follows") if note is not None else None
    if note is not None and not follows and TYPE_FOLDER.get(note.type) != move["to"]:  # a part or log goes with its hub
        return None, f"a {note.type} note belongs in {TYPE_FOLDER.get(note.type, 'another folder')}/"
    if not move.get("intoParent"):
        return dst / path.relative_to(src), ""
    if note is None:
        return None, "not a note, and it has no change to sit beside"
    named = {c.name.lower() for c in (v.resolve(t) for t in note.rels["parent"]) if c and c.type == "change"}
    changes = [n for n in v.notes if n.type == "change" and n.name.lower() in named]
    change = next((c for c in changes if in_moved_folder(c.rel)), changes[0] if changes else None)  # the old layout's own
    if change is None:
        return None, "its parent change was not found"
    if change.path.parent in held:
        return None, f"its change stays in {change.path.parent.relative_to(v.root).as_posix()}/"
    return folder_destination(v, change.path).parent / path.name, ""


def migrate_folders(v: Vault, a: argparse.Namespace) -> int:
    """Move each note out of a folder the schema moved (ADR-022), print each move, and remove the emptied folders.

    Only a note of a type that lives in the new folder moves; a release note goes beside its change, wherever that
    change lands. Anything else is named for a person. Returns how many files it moved, or would move.
    """
    tag = "[DRY] would " if a.dry_run else ""
    notes = {n.path: n for n in v.notes}
    held = held_folders(v)
    count = 0
    for move in FOLDER_MOVES:
        src = v.root / move["from"]
        if not src.is_dir():
            continue
        for path in sorted(p for p in src.rglob("*") if p.is_file() and p.name not in JUNK_FILES):
            old = path.relative_to(v.root).as_posix()
            target, why = folder_move_target(v, move, path, notes, held)
            if target is None:
                print(f"skip    {old}: {why}; move it by hand")
                continue
            new = target.relative_to(v.root).as_posix()
            if target.exists():
                print(f"skip    {old}: {new} already exists; move it by hand")
                continue
            print(f"{tag}{'move':7} {old} -> {new}")
            count += 1
            if not a.dry_run:
                target.parent.mkdir(parents=True, exist_ok=True)
                path.rename(target)
        if not a.dry_run:
            remove_empty(src, v.root)
    return count


def remove_empty(folder: Path, root: Path) -> None:
    """Remove ``folder`` and its subfolders when they hold nothing but system files, then each emptied parent up to ``root``."""
    def empty(d: Path) -> bool:
        return all(c.is_file() and c.name in JUNK_FILES for c in d.iterdir())

    def clear(d: Path) -> None:
        for c in d.iterdir():
            c.unlink()
        d.rmdir()

    for sub in sorted((p for p in folder.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if empty(sub):
            clear(sub)
    while folder != root and folder.is_dir() and empty(folder):
        clear(folder)
        print(f"removed {folder.relative_to(root).as_posix()}/ (empty)")
        folder = folder.parent


DECISION_REJECTED = re.compile(r"^\*\*Decision:\*\*\s*rejected", re.M | re.I)
REQUEST_FIELD = re.compile(r"^\*\*(Change to|Ask|Impact):\*\*\s*(.*)$", re.M)


def change_from_request(n: Note, text: str) -> str:
    """A v2 change request (CHG-nnn) as a change: its ask is the outcome, and its whole text is kept as evidence."""
    end = text.find("\n---", 3) + 4
    head, body = text[:end], text[end:].lstrip("\n")
    title, _, rest = body.partition("\n") if body.startswith("# ") else (f"# {n.name}", "", body)
    fields = {k.lower(): val.strip() for k, val in REQUEST_FIELD.findall(rest)}
    outcome = fields.get("ask") or n.summary or "to be stated"
    sections = [
        title, "", "## TL;DR", f"- **Outcome:** {outcome}", "", "## Evidence",
        "Carried over from the change request, as written:", "", rest.strip(), "",
        "## Delta", "", "## Relies on", "", "## Why this way", "", "## Acceptance", "- [ ] ", "",
        "## Tasks", "", "## Close", "",
    ]
    return head + "\n\n" + "\n".join(sections)


def in_moved_folder(rel: str) -> bool:
    """True for a note in a folder the schema moved: the folder step moves it, or names it for a person."""
    return any(in_folder(rel, move["from"]) for move in FOLDER_MOVES)


def type_move(n: Note) -> tuple[dict, str, bool] | None:
    """``(move, new status, finished)`` for a note of a moved type still outside its folder, else ``None``."""
    for move in TYPE_MOVES:
        if n.type == move["type"] and not in_folder(n.rel, TYPE_FOLDER[n.type]) and not in_moved_folder(n.rel):
            status = str(move["statuses"].get(n.status, n.status))
            if DECISION_REJECTED.search(n.body):
                status = str(move.get("rejectedStatus", status))
            return move, status, status in CLOSED
    return None


def missing_repo(n: Note, v: Vault) -> str:
    """The repo to write on a change that names none: the vault's only one. With several, a person chooses."""
    return next(iter(v.repos)) if n.type == "change" and not prop(n, "repo") and len(v.repos) == 1 else ""


def migrate_moves(v: Vault, a: argparse.Namespace, managed: set[str]) -> set[str]:
    """Move each note of a moved type into its folder. Returns the names it handled."""
    tag = "[DRY] would " if a.dry_run else ""
    handled: set[str] = set()
    for n in v.notes:
        found = None if n.rel in managed else type_move(n)
        if found is None:
            continue
        move, status, finished = found
        target = v.root / TYPE_FOLDER[n.type] / n.name / f"{n.name}.md"
        rel = target.relative_to(v.root).as_posix()
        handled.add(n.name)
        if target.exists():
            print(f"skip    {n.rel}: {rel} already exists; move it by hand")
            continue
        raw = n.path.read_bytes()
        bom, newline = raw.startswith(b"\xef\xbb\xbf"), "\r\n" if b"\r\n" in raw else "\n"
        text = raw.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
        text = set_property(text, "status", status)
        if finished and not n.schema:  # made before stamps: record the shape it has, or the 2.6.0 rules would judge it
            text = set_property(text, "schema", f'"{UNSTAMPED_VERSION}"')
        if not finished:
            text = set_property(change_from_request(n, text), "schema", f'"{TEMPLATE_VERSION[n.type]}"')
        repo = missing_repo(n, v)
        if repo:
            text = set_property(text, "repo", f'"{repo}"')
        kept = f"keeps its text and its {n.schema or UNSTAMPED_VERSION} stamp" if finished else f"rewritten, stamped {TEMPLATE_VERSION[n.type]}"
        print(f"{tag}{'move':7} {n.rel} -> {rel}: {n.status} -> {status}, {kept}" + (f", repo {repo}" if repo else ""))
        if not a.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(("\ufeff" if bom else "").encode("utf-8") + text.replace("\n", newline).encode("utf-8"))
            n.path.unlink()
    return handled


def cmd_migrate(v: Vault, a: argparse.Namespace) -> int:
    """Apply each template change in order to the notes made before it, and stamp them. Never a managed file."""
    tag = "[DRY] would " if a.dry_run else ""
    moved = migrate_folders(v, a)
    if moved and not a.dry_run:
        v = Vault(v.root)  # the notes have new paths
    elif moved:
        print("(the lines below name the notes where they are now)")
    managed = managed_paths(v)
    handled = migrate_moves(v, a, managed)
    count = len(handled)
    kept_order = order_needs(v)
    for n in v.notes:
        plan = None if n.rel in managed or n.name in handled else migration_plan(n)
        before = kept_order.get(n.name)  # the task before it, when its change was planned in order
        repo = "" if n.rel in managed or n.name in handled else missing_repo(n, v)
        if plan is None and before is None and not repo:
            continue
        want, steps = plan or (n.schema, [])  # a task already at its template's version only gets its need
        raw = n.path.read_bytes()
        bom, newline = raw.startswith(b"\xef\xbb\xbf"), "\r\n" if b"\r\n" in raw else "\n"
        text = raw.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
        for step in steps:
            text = step(n, text)
        if before is not None:
            text = set_property(text, "depends_on", f'["[[{before.name}]]"]')
        if repo:  # a finished change gets this one property too, and keeps its stamp
            text = set_property(text, "repo", f'"{repo}"')
        if want and plan is not None:
            text = set_property(text, "schema", f'"{want}"')
        # Keep the note's own line endings and BOM: a note made on Windows must not become a whole-file diff.
        data = ("\ufeff" if bom else "").encode("utf-8") + text.replace("\n", newline).encode("utf-8")
        done = ", ".join([step.__doc__ for step in steps] + ([f"needs {task_label(before)}, the task before it"] if before is not None else []) + ([f"repo is {repo}"] if repo else []))
        stamp = f"{n.schema or 'no stamp'} -> {want}" if plan is not None or before is not None else f"keeps {n.schema or 'no stamp'}"
        print(f"{tag}{'migrate':7} {n.rel}: {stamp}" + (f" ({done})" if done else ""))
        count += 1
        if not a.dry_run:
            n.path.write_bytes(data)
    kept = [n for n in v.notes if n.rel not in managed and n.name not in handled and n.status in CLOSED and n.fm and template_lag(n)]
    if kept:  # ADR-020: listed once, never brought forward
        print(f"{len(kept)} finished note(s) keep their stamp.")
    if moved:
        print(f"{moved} file(s) {'would be moved' if a.dry_run else 'moved'} to a new folder.")
    if count or not moved:
        print("Every note is current." if not count else f"{count} note(s) {'would be migrated' if a.dry_run else 'migrated'}.")
    return 0


def cmd_schema() -> int:
    """Print the rules this script enforces: the one place a skill or a person looks them up."""
    order = SCHEMA["statuses"]
    listed = lambda group: ", ".join(s for s in order if s in group)  # noqa: E731
    print(f"schema {SCHEMA_VERSION}")
    print(f"statuses: {', '.join(order)}")
    print(f"closed (hidden from the default index): {listed(CLOSED)}")
    print(f"inactive (skipped by impact and briefs): {listed(INACTIVE)}")
    print(f"gate open (a person has agreed): {listed(GATE_OPEN)}")
    print(f"relations: {', '.join(RELATIONS)}")
    print(f"relations that carry impact: {', '.join(IMPACT_REVERSE)}")
    print(f"summary: at most {SUMMARY_MAX_WORDS} words")
    print("type | folder | word budget | required properties")
    for name, spec in SCHEMA["types"].items():
        line = f"{name} | {spec['folder']}/ | {spec.get('wordBudget', '-')} | {', '.join(spec.get('required', []))}"
        if spec.get("statuses"):
            line += f" | statuses: {', '.join(spec['statuses'])}"
        if spec.get("follows"):
            line += f" | folder and statuses follow its {spec['follows']}"
        print(line)
    return 0


def comma_set(text: str) -> set[str]:
    """``"ui, data,"`` -> ``{"ui", "data"}``: spaces and empty items are dropped."""
    return {item.strip() for item in text.split(",") if item.strip()}


def comma_list(text: str) -> list[str]:
    return [item.strip() for item in text.split(",") if item.strip()]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("vault", type=Path)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("index", "brief"):
        s = sub.add_parser(name)
        s.add_argument("--type", type=comma_set)
        s.add_argument("--tag")
        s.add_argument("--all", action="store_true", help=f"include closed notes ({', '.join(sorted(CLOSED))})")
    sub.choices["index"].add_argument("--status", type=comma_set)
    sub.choices["index"].add_argument("--project", help="only the notes of this project, and those that cover every project")
    sub.choices["index"].add_argument("--tasks", action="store_true", help="include task notes, which are left out by default")
    s = sub.add_parser("close", help="the script's half of the close: --check, --pending, or --release")
    s.add_argument("change", nargs="?")
    mode = s.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="list the parts, what the change relies on, and closes since (default)")
    mode.add_argument("--pending", action="store_true", help="list each change that is agreed or in progress, not closed")
    mode.add_argument("--release", action="store_true", help="write the release note from the three answers")
    s.add_argument("--today", help="the date for the release note (YYYY-MM-DD); default today")
    s = sub.add_parser("work", help="a design's, an epic's, or a project's changes, grouped by epic, with what can start now; writes nothing")
    s.add_argument("note", nargs="?", help="a design or an epic; with --project it may be left out")
    s.add_argument("--project", help="only the changes of this project")
    s = sub.add_parser("tasks", help="where a change stands and which tasks can start, in one line, then its tasks in order")
    s.add_argument("change")
    s.add_argument("--table", action="store_true", help="print the written task table for the change's Tasks section")
    sub.choices["brief"].add_argument("--level", type=int, default=0)
    sub.choices["brief"].add_argument("--note", type=comma_list, help="only these notes, by name (comma-separated)")
    s = sub.add_parser("impact")
    s.add_argument("note")
    s.add_argument("--depth", type=int, default=3)
    sub.add_parser("lint")
    s = sub.add_parser("stale", help="list notes whose status looks wrong, with the reason; changes nothing")
    s.add_argument("--today", help="the date ages are counted from (YYYY-MM-DD); default today")
    sub.add_parser("stats")
    sub.add_parser("schema", help="print the note types, folders, statuses, and word budgets")
    s = sub.add_parser("lexcheck")
    s.add_argument("file", help="a text or Markdown file to check against the lexicon's avoid lists")
    s = sub.add_parser("init")
    s.add_argument("--project", help="project name for _meta/vault.json (default: the folder name)")
    s.add_argument("--repo", help="repo URL for _meta/vault.json")
    s.add_argument("--areas", type=comma_set, help="comma-separated area names for tags")
    s.add_argument("--assets", help="the plugin's assets/vault folder (default: beside this script's plugin)")
    s = sub.add_parser("migrate", help="bring notes made from older templates up to date, and stamp them")
    s.add_argument("--dry-run", action="store_true", help="list what would change and change nothing")
    s = sub.add_parser("update")
    s.add_argument("--dry-run", action="store_true", help="show what would change and change nothing")
    s.add_argument("--assets", help="the plugin's assets/vault folder (default: beside this script's plugin)")
    s = sub.add_parser("repo", help="the repo and project of the working folder, and whether a change is built there; writes nothing")
    s.add_argument("change", nargs="?", help="a change that must belong to this repo")
    s.add_argument("--origin", help="the repo's address (default: the working folder's git origin)")
    s = sub.add_parser("commit-check", help="what this branch's commits leave to write in the task notes; changes no note")
    s.add_argument("change", nargs="?", help="the change the branch is for (default: found by the branch's name)")
    s = s.add_mutually_exclusive_group()
    s.add_argument("--hook", choices=("status", "install", "decline", "remove"), help="the git hook that runs the check after each commit in this clone")
    s.add_argument("--base", help="list each commit since this ref, such as origin/main, that no task names (default: look at the newest commit only)")
    s = sub.add_parser("comments", help="a note's open comments and answers to check, and where they are recorded; writes nothing")
    s.add_argument("note")
    s.add_argument("--json", action="store_true", help="print it as JSON, for a tool")
    s = sub.add_parser("gate", help="the checks before a note's status changes; writes nothing")
    s.add_argument("note")
    s.add_argument("--to", required=True, metavar="STATUS", help="the status it would move to")
    s.add_argument("--json", action="store_true", help="print it as JSON, for a tool")
    s = sub.add_parser("add-project", help="add a project to the vault's settings; changes no note")
    s.add_argument("--name", required=True, help="the project's name: lowercase words joined with hyphens")
    s.add_argument("--charter", help="the name of its charter note (default: {name}-charter)")
    r = sub.add_parser("add-repo", help="add a repo to a project in the vault's settings; changes no note")
    r.add_argument("--project", required=True, help="the project that owns the repo")
    for s in (s, r):
        s.add_argument("--repo", required=True, help="the repo's address")
        s.add_argument("--repo-name", help="the repo's name in this vault (default: the last part of its address)")
        s.add_argument("--dry-run", action="store_true", help="show the project list and change nothing")
    a = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    root = a.vault.expanduser().resolve()
    if a.cmd == "schema":
        return cmd_schema()
    if a.cmd == "init":
        return cmd_init(root, a)
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 2
    if a.cmd == "update":
        return cmd_update(root, a)
    v = Vault(root)
    return {"index": cmd_index, "impact": cmd_impact, "brief": cmd_brief,
            "lint": cmd_lint, "stats": cmd_stats, "lexcheck": cmd_lexcheck, "stale": cmd_stale,
            "migrate": cmd_migrate, "tasks": cmd_tasks, "work": cmd_work, "close": cmd_close,
            "add-project": cmd_add, "add-repo": cmd_add, "repo": cmd_repo, "commit-check": cmd_commit_check,
            "comments": cmd_comments, "gate": cmd_gate}[a.cmd](v, a)


if __name__ == "__main__":
    sys.exit(main())
