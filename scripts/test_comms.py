# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for the axiom-comms session hook (stdlib only).

    uv run scripts/test_comms.py
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = REPO_ROOT / "plugins" / "axiom-comms"
sys.path.insert(0, str(PLUGIN / "scripts"))

import comms_context  # noqa: E402

RULES = PLUGIN / "assets" / "comms-rules.md"
# The rules are added to every session, so their size is a cost every session pays.
TOKEN_BUDGET = 300


def run(env: dict[str, str] | None = None, rules: Path = RULES) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = comms_context.main(env={} if env is None else env, rules=rules)
    return code, out.getvalue()


class Hook(unittest.TestCase):
    def test_it_prints_the_rules_as_session_context(self):
        code, out = run()
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertEqual(payload["hookSpecificOutput"]["additionalContext"], RULES.read_text(encoding="utf-8").strip())
        self.assertEqual(out.count("\n"), 1)  # one JSON object on one line

    def test_it_can_be_turned_off_without_uninstalling(self):
        for value in ("off", "OFF", "0", "false", " no "):
            with self.subTest(value=value):
                self.assertEqual(run({"AXIOM_COMMS": value}), (0, ""))
        self.assertNotEqual(run({"AXIOM_COMMS": "on"})[1], "")

    def test_a_missing_or_empty_rules_file_prints_nothing_and_still_exits_0(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(rules=Path(d) / "missing.md"), (0, ""))
            empty = Path(d) / "empty.md"
            empty.write_text("\n\n", encoding="utf-8")
            self.assertEqual(run(rules=empty), (0, ""))

    def test_it_runs_as_a_script_with_nothing_on_stdin(self):
        result = subprocess.run(
            [sys.executable, str(PLUGIN / "scripts" / "comms_context.py")],
            input="",
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("additionalContext", json.loads(result.stdout)["hookSpecificOutput"])


class Rules(unittest.TestCase):
    def setUp(self):
        self.text = RULES.read_text(encoding="utf-8").strip()

    def test_the_rules_fit_the_budget(self):
        # Two rough counts: 4 characters per token, and 1.3 tokens per word.
        self.assertLessEqual(len(self.text) / 4, TOKEN_BUDGET)
        self.assertLessEqual(len(self.text.split()) * 1.3, TOKEN_BUDGET)

    def test_the_rules_say_which_copy_wins(self):
        # The vault keeps the long form as principles. Nothing keeps the copies in step: the nearer one wins.
        self.assertRegex(self.text, r"person's own instructions win first, then the project's principles, then these rules")

    def test_the_rules_ask_for_a_yes_only_after_naming_the_losses(self):
        # say-it-without-jargon and agreement-shows-losses: nobody agrees to a loss they were not shown.
        self.assertRegex(self.text, r"Before a yes, name what the reader loses, sees move, or must redo\. Each gets its own yes, even past 3\.")

    def test_the_rules_follow_themselves(self):
        groups = [block.splitlines() for block in self.text.split("\n\n")]
        for lines in groups:
            items = [line for line in lines if line.startswith("- ")]
            self.assertLessEqual(len(items), 5, lines[0])
        for sentence in self.text.replace("\n", " ").split(". "):
            self.assertLessEqual(len(sentence.split()), 20, sentence)


class Manifest(unittest.TestCase):
    def test_the_hook_runs_the_script_through_the_plugin_root_and_never_blocks(self):
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(list(hooks), ["SessionStart"])
        (entry,) = hooks["SessionStart"]
        self.assertEqual(entry["matcher"], "startup|clear|compact")
        (hook,) = entry["hooks"]
        self.assertEqual(hook["type"], "command")
        self.assertEqual(hook["command"], 'uv run "${CLAUDE_PLUGIN_ROOT}/scripts/comms_context.py" || true')

    def test_the_plugin_is_listed_in_the_marketplace_without_a_version(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "axiom-comms")
        market = json.loads((REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        (entry,) = [p for p in market["plugins"] if p["name"] == "axiom-comms"]
        self.assertEqual(entry["source"], "./plugins/axiom-comms")
        self.assertNotIn("version", entry)


if __name__ == "__main__":
    unittest.main()
