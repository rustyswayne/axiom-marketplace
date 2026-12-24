# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for the story-author write helper (stdlib only, no network).

    uv run scripts/test_wit_write.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(
    0, str(REPO_ROOT / "plugins" / "axiom-repos" / "skills" / "story-author" / "scripts")
)

import wit_write  # noqa: E402

DESCRIPTION = "System.Description"
ACCEPTANCE = "Microsoft.VSTS.Common.AcceptanceCriteria"
REPRO = "Microsoft.VSTS.TCM.ReproSteps"


def ok_body(item_id: int = 7) -> str:
    return json.dumps({"id": item_id, "_links": {"html": {"href": f"https://ado/edit/{item_id}"}}})


class FakeAdo(wit_write.AdoClient):
    """An ``AdoClient`` whose ``_send`` records each request and replays canned answers."""

    def __init__(self, answers: list[tuple[int, str, str]] | None = None) -> None:
        super().__init__("https://dev.azure.com/org", "My Project (X)", "token")
        self.sent: list[tuple[str, list[dict]]] = []
        self.answers = list(answers or [])

    def _send(self, url, body):
        self.sent.append((url, body))
        return self.answers.pop(0) if self.answers else (200, "", ok_body())


def by_path(patch: list[dict]) -> dict[str, dict]:
    return {entry["path"]: entry for entry in patch}


class Create(unittest.TestCase):
    def run_one(self, op: dict, ado: FakeAdo | None = None) -> tuple[dict, FakeAdo]:
        ado = ado or FakeAdo()
        return wit_write.run_operations(ado, [op], "Proj\\Team")[0], ado

    def test_a_story_is_written_as_markdown_in_the_team_area(self):
        result, ado = self.run_one(
            {
                "action": "create",
                "title": "T",
                "description": "## Summary",
                "acceptance_criteria": "- [ ] a",
                "tags": ["a", "b"],
                "assigned_to": "u@example.com",
                "parent_id": 42,
            }
        )
        self.assertEqual(result, {"action": "create", "id": 7, "web_url": "https://ado/edit/7"})
        url, patch = ado.sent[0]
        self.assertEqual(
            url,
            "https://dev.azure.com/org/My%20Project%20%28X%29/_apis/wit/workitems/$User%20Story?api-version=7.1",
        )
        fields = by_path(patch)
        self.assertEqual(fields["/fields/System.Title"]["value"], "T")
        self.assertEqual(fields["/fields/System.AreaPath"]["value"], "Proj\\Team")
        self.assertEqual(fields[f"/fields/{DESCRIPTION}"]["value"], "## Summary")
        self.assertEqual(fields[f"/multilineFieldsFormat/{DESCRIPTION}"]["value"], "markdown")
        self.assertEqual(fields[f"/multilineFieldsFormat/{ACCEPTANCE}"]["value"], "markdown")
        self.assertEqual(fields["/fields/System.Tags"]["value"], "a; b")
        self.assertEqual(fields["/fields/System.AssignedTo"]["value"], "u@example.com")
        self.assertEqual(
            fields["/relations/-"]["value"],
            {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": "https://dev.azure.com/org/My%20Project%20%28X%29/_apis/wit/workitems/42",
            },
        )

    def test_an_epic_from_its_template_is_the_parent_of_each_change_story(self):
        template = (REPO_ROOT / "plugins" / "axiom-repos" / "skills" / "story-author" / "templates" / "epic.md").read_text(encoding="utf-8")
        self.assertIn('work_item_type: "Epic"', template)
        self.assertIn("requires_acceptance_criteria: false", template)
        self.assertNotIn("acceptance_criteria_template", template)
        for heading in ("## Goal", "## Changes"):
            self.assertIn(heading, template)
        ado = FakeAdo([(200, "", ok_body(500)), (200, "", ok_body(501))])
        epic = wit_write.run_operations(ado, [{"action": "create", "work_item_type": "Epic", "title": "Rework the report", "description": "## Goal"}], "Proj\\Team")[0]
        wit_write.run_operations(ado, [{"action": "create", "title": "New column", "parent_id": epic["id"]}], "Proj\\Team")
        self.assertIn("/wit/workitems/$Epic?", ado.sent[0][0])
        self.assertNotIn("/relations/-", by_path(ado.sent[0][1]))
        self.assertEqual(by_path(ado.sent[1][1])["/relations/-"]["value"]["url"].rsplit("/", 1)[1], "500")

    def test_optional_fields_are_left_out(self):
        _, ado = self.run_one({"action": "create", "title": "T", "work_item_type": "Feature"})
        url, patch = ado.sent[0]
        self.assertIn("/wit/workitems/$Feature?", url)
        paths = set(by_path(patch))
        self.assertNotIn(f"/fields/{ACCEPTANCE}", paths)
        self.assertNotIn("/fields/System.Tags", paths)
        self.assertNotIn("/fields/System.AssignedTo", paths)
        self.assertNotIn("/relations/-", paths)

    def test_a_bug_gets_repro_steps_in_a_second_request(self):
        result, ado = self.run_one(
            {"action": "create", "work_item_type": "Bug", "title": "[BUG] x", "repro_steps": "1. go"}
        )
        self.assertNotIn("error", result)
        self.assertEqual(len(ado.sent), 2)
        url, patch = ado.sent[1]
        self.assertIn("/wit/workitems/7?", url)
        fields = by_path(patch)
        self.assertEqual(fields[f"/fields/{REPRO}"]["value"], "1. go")
        self.assertEqual(fields[f"/multilineFieldsFormat/{REPRO}"]["value"], "markdown")

    def test_a_failed_repro_write_keeps_the_new_id(self):
        ado = FakeAdo([(200, "", ok_body(9)), (400, "", "bad field")])
        result, _ = self.run_one(
            {"action": "create", "work_item_type": "Bug", "title": "[BUG] x", "repro_steps": "s"}, ado
        )
        self.assertEqual(result["id"], 9)
        self.assertIn("created, but repro_steps was not written", result["error"])

    def test_a_missing_title_or_unknown_key_sends_nothing(self):
        result, ado = self.run_one({"action": "create"})
        self.assertIn("needs a 'title'", result["error"])
        result2, ado2 = self.run_one({"action": "create", "title": "T", "state": "Active"})
        self.assertIn("does not support: state", result2["error"])
        self.assertEqual(ado.sent + ado2.sent, [])


class Update(unittest.TestCase):
    def run_one(self, op: dict, ado: FakeAdo | None = None) -> tuple[dict, FakeAdo]:
        ado = ado or FakeAdo()
        return wit_write.run_operations(ado, [op], "Proj\\Team")[0], ado

    def test_only_the_given_fields_are_replaced_and_stay_markdown(self):
        result, ado = self.run_one({"action": "update", "id": 7, "description": "new", "title": "T2"})
        self.assertEqual(result["id"], 7)
        url, patch = ado.sent[0]
        self.assertIn("/wit/workitems/7?api-version=7.1", url)
        fields = by_path(patch)
        self.assertEqual(fields[f"/fields/{DESCRIPTION}"]["op"], "replace")
        self.assertEqual(fields[f"/multilineFieldsFormat/{DESCRIPTION}"]["value"], "markdown")
        self.assertEqual(fields["/fields/System.Title"]["op"], "replace")
        self.assertNotIn(f"/fields/{ACCEPTANCE}", fields)

    def test_repro_steps_alone_is_one_request(self):
        result, ado = self.run_one({"action": "update", "id": 7, "repro_steps": "s"})
        self.assertEqual(len(ado.sent), 1)
        self.assertEqual(result["web_url"], "https://ado/edit/7")

    def test_no_fields_no_id_and_unsupported_keys_are_errors(self):
        nothing, ado = self.run_one({"action": "update", "id": 7})
        self.assertIn("no fields to update", nothing["error"])
        no_id, _ = self.run_one({"action": "update", "title": "T"})
        self.assertIn("needs the work item 'id'", no_id["error"])
        tags, _ = self.run_one({"action": "update", "id": 7, "tags": ["a"]})
        self.assertIn("does not support: tags", tags["error"])
        self.assertEqual(ado.sent, [])


class Batch(unittest.TestCase):
    def test_a_failure_does_not_stop_the_other_operations(self):
        ado = FakeAdo([(400, "", "nope"), (200, "", ok_body(11))])
        results = wit_write.run_operations(
            ado,
            [
                {"action": "create", "title": "A"},
                {"action": "create", "title": "B"},
                {"action": "delete", "id": 1},
            ],
            "Proj\\Team",
        )
        self.assertIn("AdoRequestError: ADO REST returned 400", results[0]["error"])
        self.assertEqual(results[0]["op"], "A")
        self.assertEqual(results[1]["id"], 11)
        self.assertIn("unknown action 'delete'", results[2]["error"])


class Responses(unittest.TestCase):
    def test_a_sign_in_redirect_or_203_is_a_rejected_pat(self):
        for answer in [(302, "https://x.vssps.visualstudio.com/_signin?realm=y", ""), (203, "", "<html>")]:
            with self.subTest(answer=answer), self.assertRaises(wit_write.AdoPatRejectedError):
                FakeAdo([answer]).patch("/wit/workitems/1", [])

    def test_other_redirects_errors_and_non_json_are_request_errors(self):
        answers = [(302, "https://elsewhere/", ""), (404, "", "missing"), (200, "", "<html>"), (200, "", "[]")]
        answers.append((403, "", "denied"))  # for a PAT, a 403 is a permission error
        for answer in answers:
            with self.subTest(answer=answer):
                with self.assertRaises(wit_write.AdoRequestError) as caught:
                    FakeAdo([answer]).patch("/wit/workitems/1", [])
                self.assertNotIsInstance(caught.exception, wit_write.AdoPatRejectedError)

    def test_the_pat_is_sent_as_basic_auth_with_an_empty_user(self):
        headers = wit_write.AdoClient("https://dev.azure.com/org", "P", "abc")._headers
        self.assertEqual(headers["Authorization"], "Basic OmFiYw==")  # base64(":abc")
        self.assertEqual(headers["Content-Type"], "application/json-patch+json")


class Config(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.work = self.root / "repo" / "src"
        self.work.mkdir(parents=True)
        old = Path.cwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, old)
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("ADO_PAT", None)
        az = mock.patch.object(wit_write, "_az_token", return_value=None)  # never the real az
        self.az = az.start()
        self.addCleanup(az.stop)

    def write_project(self, entry: dict) -> None:
        folder = self.root / "repo" / ".teamwork"
        folder.mkdir()
        (folder / "project.json").write_text(
            json.dumps({"organization": "org", "projects": [entry]}), encoding="utf-8"
        )

    def test_dotenv_lines(self):
        parsed = wit_write._parse_dotenv(
            '# note\nexport A=1\nB="two words"\nC=\'x\'\nD=val # trailing\nE=\n\nnot a pair\n'
        )
        self.assertEqual(parsed, {"A": "1", "B": "two words", "C": "x", "D": "val", "E": ""})

    def test_dotenv_above_the_cwd_is_loaded_and_the_environment_wins(self):
        (self.root / "repo" / ".env").write_text("ADO_PAT=from-file\nOTHER_X=1\n", encoding="utf-8")
        wit_write._load_dotenv()
        self.assertEqual(os.environ["ADO_PAT"], "from-file")
        os.environ["ADO_PAT"] = "from-env"
        wit_write._load_dotenv()
        self.assertEqual(os.environ["ADO_PAT"], "from-env")

    def test_config_reads_the_area_path_or_builds_it_from_the_team(self):
        os.environ["ADO_PAT"] = "t"
        self.write_project({"name": "P", "team": "T", "default": True})
        org, project, area, cred = wit_write._load_config(None)
        self.assertEqual((org, project, area), ("https://dev.azure.com/org", "P", "P\\T"))
        self.assertEqual((cred.scheme, cred.token, cred.source), ("Basic", "OnQ=", "ADO_PAT"))  # base64(":t")
        (self.root / "repo" / ".teamwork" / "project.json").write_text(
            json.dumps({"organization": "org", "projects": [{"name": "P", "areaPath": "P\\Nested\\T"}]}),
            encoding="utf-8",
        )
        self.assertEqual(wit_write._load_config(None)[2], "P\\Nested\\T")

    def test_missing_config_is_a_config_error(self):
        with self.assertRaisesRegex(wit_write._ConfigError, "project.json not found"):
            wit_write._load_config(None)
        self.write_project({"name": "P", "team": "T"})
        with self.assertRaisesRegex(wit_write._ConfigError, r"run `az login`.*or set ADO_PAT"):
            wit_write._load_config(None)
        os.environ["ADO_PAT"] = "t"
        with self.assertRaisesRegex(wit_write._ConfigError, "'Other' not found"):
            wit_write._load_config("Other")

    def test_the_az_login_comes_first_and_a_pat_is_the_fallback(self):
        self.write_project({"name": "P", "team": "T"})
        os.environ["ADO_PAT"] = "t"
        self.az.return_value = "az-token"
        cred = wit_write._load_config(None)[3]
        self.assertEqual((cred.scheme, cred.token, cred.source), ("Bearer", "az-token", "az"))
        self.assertEqual(cred.fallback.source, "ADO_PAT")  # tried if ADO refuses the az token
        self.az.return_value = None
        self.assertEqual(wit_write._load_config(None)[3].source, "ADO_PAT")

    def test_a_tenant_in_project_json_is_passed_to_az(self):
        self.write_project({"name": "P", "team": "T"})
        self.az.return_value = "az-token"
        wit_write._load_config(None)
        self.az.assert_called_with(None)
        project_json = self.root / "repo" / ".teamwork" / "project.json"
        data = json.loads(project_json.read_text(encoding="utf-8"))
        project_json.write_text(json.dumps({**data, "tenant": "org-tenant"}), encoding="utf-8")
        wit_write._load_config(None)
        self.az.assert_called_with("org-tenant")

    def test_an_az_login_alone_is_enough(self):
        self.write_project({"name": "P", "team": "T"})
        self.az.return_value = "az-token"
        self.assertEqual(wit_write._load_config(None)[3].scheme, "Bearer")


class AzToken(unittest.TestCase):
    """``_az_token``: any way az can fail means "no az login", never an exception."""

    def run_az(self, which: str | None = "/usr/bin/az", **result) -> str | None:
        done = mock.Mock(returncode=result.get("code", 0), stdout=result.get("out", "tok\n"))
        effect = result.get("raises")
        with mock.patch.object(wit_write.shutil, "which", return_value=which), mock.patch.object(
            wit_write.subprocess, "run", return_value=done, side_effect=effect
        ) as run:
            token = wit_write._az_token()
        self.calls = run.call_args_list
        return token

    def test_a_signed_in_az_gives_its_token_for_azure_devops(self):
        self.assertEqual(self.run_az(), "tok")
        command = self.calls[0].args[0]
        self.assertEqual(command[:3], ["/usr/bin/az", "account", "get-access-token"])
        self.assertIn(wit_write.ADO_RESOURCE, command)
        self.assertIn("timeout", self.calls[0].kwargs)
        self.assertNotIn("--tenant", command)

    def test_a_tenant_is_passed_as_tenant(self):
        with mock.patch.object(wit_write.shutil, "which", return_value="/usr/bin/az"), mock.patch.object(
            wit_write.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="tok")
        ) as run:
            wit_write._az_token("org-tenant")
        command = run.call_args.args[0]
        self.assertEqual(command[command.index("--tenant") + 1], "org-tenant")

    def test_no_az_not_signed_in_or_a_failure_gives_none(self):
        self.assertIsNone(self.run_az(which=None))
        self.assertEqual(self.calls, [])  # nothing is run when az is not installed
        self.assertIsNone(self.run_az(code=1, out=""))
        self.assertIsNone(self.run_az(out="  \n"))
        self.assertIsNone(self.run_az(raises=wit_write.subprocess.TimeoutExpired("az", 30)))
        self.assertIsNone(self.run_az(raises=OSError("cannot run")))


class Headers(unittest.TestCase):
    def test_an_az_token_is_sent_as_bearer(self):
        cred = wit_write.Credential("Bearer", "az-token", "az")
        headers = wit_write.AdoClient("https://dev.azure.com/org", "P", cred)._headers
        self.assertEqual(headers["Authorization"], "Bearer az-token")

    def test_a_rejection_names_the_credential_that_was_refused(self):
        ado = FakeAdo([(203, "", "")])
        ado._source = "az"
        with self.assertRaisesRegex(wit_write.AdoPatRejectedError, "rejected the az credential.*az login"):
            ado.patch("/wit/workitems/1", [])

    def test_a_refused_az_token_tries_the_pat_once_and_keeps_it(self):
        pat = wit_write._pat_credential("abc")
        ado = FakeAdo([(403, "", "identity has not been materialized"), (200, "", ok_body(5))])
        ado._sign_in_with(wit_write.Credential("Bearer", "az-token", "az", pat))
        self.assertEqual(ado.patch("/wit/workitems/5", [])["id"], 5)
        self.assertEqual(len(ado.sent), 2)
        self.assertEqual((ado._source, ado._headers["Authorization"]), ("ADO_PAT", "Basic OmFiYw=="))
        ado.patch("/wit/workitems/5", [])
        self.assertEqual(len(ado.sent), 3)  # later requests go straight to the PAT

    def test_a_refused_az_token_with_no_pat_names_the_tenant(self):
        for status in (401, 403):
            ado = FakeAdo([(status, "", "")])
            ado._sign_in_with(wit_write.Credential("Bearer", "az-token", "az"))
            with self.subTest(status=status), self.assertRaisesRegex(
                wit_write.AdoCredentialRejectedError, "az credential.*`tenant`"
            ):
                ado.patch("/wit/workitems/1", [])

    def test_the_old_error_name_still_works(self):
        self.assertIs(wit_write.AdoPatRejectedError, wit_write.AdoCredentialRejectedError)


if __name__ == "__main__":
    unittest.main()
