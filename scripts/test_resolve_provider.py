# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise provider discovery from the workflow's working directory."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


RESOLVER = (
    Path(__file__).resolve().parents[1] / "plugins/axiom-repos/scripts/resolve_provider.py"
)


class ProviderDiscovery(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.nested = self.root / "nested" / "work"
        self.nested.mkdir(parents=True)

    def write_settings(self, directory, settings):
        path = directory / ".teamwork" / "project.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(settings), encoding="utf-8")
        return path

    def run_resolver(self):
        return subprocess.run(
            [sys.executable, "-B", str(RESOLVER)],
            cwd=self.nested,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )

    def test_non_git_workspace_uses_parent_settings(self):
        settings = self.write_settings(self.root, {"organization": "fixture"})
        result = self.run_resolver()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines(), ["ado", str(settings)])

    def test_nested_checkout_uses_parent_settings(self):
        (self.nested.parent / ".git").mkdir()
        settings = self.write_settings(self.root, {"provider": "ado"})
        result = self.run_resolver()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines(), ["ado", str(settings)])

    def test_github_settings_resolve_over_parent_and_organization(self):
        self.write_settings(self.root, {"organization": "fixture"})
        settings = self.write_settings(
            self.nested.parent, {"provider": "github", "organization": "fixture"}
        )
        result = self.run_resolver()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines(), ["github", str(settings)])

    def test_nearest_settings_win(self):
        self.write_settings(self.root, {"organization": "fixture"})
        for settings, guidance in (
            ({"provider": None, "organization": "fixture"}, "Invalid provider"),
            ({"vault": {"name": "fixture"}}, "axiom-repos:init-solution"),
        ):
            with self.subTest(settings=settings):
                self.write_settings(self.nested.parent, settings)
                result = self.run_resolver()
                self.assertEqual(result.returncode, 1)
                self.assertIn(guidance, result.stdout)

    def test_malformed_settings_do_not_fall_back_to_parent(self):
        self.write_settings(self.root, {"organization": "fixture"})
        path = self.write_settings(self.nested, {})
        path.write_text("{", encoding="utf-8")
        result = self.run_resolver()
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(path), result.stdout)


if __name__ == "__main__":
    unittest.main()
