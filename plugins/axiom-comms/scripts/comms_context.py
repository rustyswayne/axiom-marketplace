# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""SessionStart hook: add the team's communication rules to the session's context.

    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/comms_context.py"

Claude Code runs this when a session starts, is cleared, or is compacted (see
``hooks/hooks.json``). It prints one JSON object whose ``additionalContext`` is the text of
``assets/comms-rules.md``, which Claude Code adds to the session.

A skill loads only when a task matches its description, so style rules kept in a skill are
missing from most sessions. A hook puts them in every session. The rules file is kept
short (about 300 tokens) because it costs that much in every session.

The hook never blocks a session: any failure prints nothing and exits 0. Set the
environment variable ``AXIOM_COMMS`` to ``off`` to turn it off without uninstalling
the plugin. Standard library only; no network, no file writes.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "assets" / "comms-rules.md"
SWITCH = "AXIOM_COMMS"
OFF = {"off", "0", "false", "no"}


def rules_text(path: Path = RULES) -> str:
    """The rules, or ``""`` when the file is missing or unreadable."""
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def hook_output(text: str) -> str:
    """The JSON a SessionStart hook prints to add ``text`` to the session's context."""
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}})


def main(env: dict[str, str] | None = None, rules: Path = RULES) -> int:
    env = dict(os.environ) if env is None else env
    try:
        if env.get(SWITCH, "").strip().lower() in OFF:
            return 0
        text = rules_text(rules)
        if text:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(hook_output(text))
    except Exception:  # noqa: BLE001 - a hook must never break the session it starts
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
