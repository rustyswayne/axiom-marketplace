# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Markdown-correct ADO work-item writer for the story-author skill.

Run it with ``uv run "${CLAUDE_PLUGIN_ROOT}/skills/story-author/scripts/wit_write.py"``.
Standard library only: no package feed. It signs in with the engineer's ``az`` login, or an ``ADO_PAT``.

Why this exists
---------------
The ``azure-devops`` MCP server stores ``System.Description`` and
``Microsoft.VSTS.Common.AcceptanceCriteria`` as **HTML** regardless of any
``format`` flag — Markdown sent through it renders as literal text. ADO *does*
support Markdown for these fields, but only when the work-item PATCH also sets
``/multilineFieldsFormat/<field>`` to ``markdown``. This script sends that PATCH
itself: it takes raw Markdown and writes it with the correct format. Use this —
never the MCP ``wit_*`` write tools — for any create/update of a work item's
prose fields.

Auth & config
-------------
* The ``az`` login comes first: the helper runs ``az account get-access-token`` for Azure
  DevOps and sends the token as a Bearer token. Nothing is stored.
  When ``.teamwork/project.json`` has a ``tenant``, the token is for that tenant.
* When ``az`` is missing or not signed in, ``ADO_PAT`` is used, read from the environment
  or a ``.env`` in/above the cwd, and sent as Basic auth. When ADO refuses the az token
  (for example a token from another tenant) and ``ADO_PAT`` is set, the PAT is tried once.
* Org and project are read from ``.teamwork/project.json`` (default entry, or
  ``--project NAME`` to override). The area path is the entry's ``areaPath``, or
  ``"{name}\\{team}"`` when that is not set.

Input
-----
A JSON document (``--input FILE`` or stdin) of the form::

    {"operations": [
      {"action": "create", "work_item_type": "User Story", "title": "...",
       "description": "## Summary\\n...", "acceptance_criteria": "- [ ] ...",
       "tags": ["migration-board"], "parent_id": 1100239,
       "assigned_to": "user@example.com"},
      {"action": "update", "id": 1100240, "description": "...",
       "acceptance_criteria": "...", "title": "...",
       "assigned_to": "user@example.com"}
    ]}

``description``/``acceptance_criteria``/``repro_steps`` are Markdown. ``repro_steps`` is
``Microsoft.VSTS.TCM.ReproSteps``, the field a Bug's form shows in place of Description,
and a Bug has no Acceptance Criteria field. For ``update``, every field except ``id`` is
optional (send only what changes). Results print as JSON, one entry per operation, and an
entry with an ``error`` carries the item's ``id`` when the item was created.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import quote

API_VERSION = "7.1"
TIMEOUT_SECONDS = 30
DESCRIPTION_FIELD = "System.Description"
ACCEPTANCE_FIELD = "Microsoft.VSTS.Common.AcceptanceCriteria"
REPRO_FIELD = "Microsoft.VSTS.TCM.ReproSteps"
PARENT_LINK = "System.LinkTypes.Hierarchy-Reverse"
# The fixed resource ID of Azure DevOps in Microsoft Entra ID: the audience of an az token.
ADO_RESOURCE = "499b84ac-1321-427f-aa17-267ca6975798"
AZ_TIMEOUT_SECONDS = 30
NO_CREDENTIAL = (
    "no Azure DevOps credential: run `az login` (recommended), "
    "or set ADO_PAT in the environment or in a .env at or above the repo root"
)


class Credential(NamedTuple):
    """How the requests sign in: ``scheme`` is ``Bearer`` (an az token) or ``Basic`` (a PAT)."""

    scheme: str
    token: str
    source: str  # "az" or "ADO_PAT", for messages; never the token
    fallback: Credential | None = None  # tried once if ADO refuses this one


def _pat_credential(pat: str) -> Credential:
    """A PAT as Basic auth: ADO takes an empty user name and the PAT as the password."""
    return Credential("Basic", base64.b64encode(f":{pat}".encode("ascii")).decode("ascii"), "ADO_PAT")


class _ConfigError(Exception):
    """Raised when ADO connection config cannot be resolved."""


class AdoRequestError(Exception):
    """The REST call failed: network error, a non-2xx status, or a non-JSON body."""


class AdoCredentialRejectedError(AdoRequestError):
    """ADO refused the az token or PAT: expired, from another tenant, or for another org."""


AdoPatRejectedError = AdoCredentialRejectedError  # the name before az sign-in; kept for callers


class AdoWriteError(Exception):
    """The operation is not valid, so no request was sent."""


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------


def _find_up(*parts: str) -> Path | None:
    """The first ``parts`` path found in the cwd or a parent (at most 10 levels up)."""
    current = Path.cwd()
    for _ in range(10):
        candidate = current.joinpath(*parts)
        if candidate.is_file():
            return candidate

        if current.parent == current:
            break

        current = current.parent

    return None


def _parse_dotenv(text: str) -> dict[str, str]:
    """``KEY=value`` lines of a ``.env`` file. Comments, ``export``, and quotes are handled."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, _, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()

        if key:
            values[key] = value

    return values


def _load_dotenv() -> None:
    """Add the nearest ``.env``'s values to the environment. A variable already set wins."""
    path = _find_up(".env")
    if path is None:
        return

    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return

    for key, value in _parse_dotenv(text).items():
        os.environ.setdefault(key, value)


def _select_entry(
    projects: list[dict[str, Any]], override: str | None
) -> dict[str, Any]:
    if not projects:
        raise _ConfigError("project.json has an empty 'projects' list")

    if not override:
        return next((p for p in projects if p.get("default")), projects[0])

    entry = next((p for p in projects if p.get("name") == override), None)
    if entry is None:
        raise _ConfigError(f"project {override!r} not found in project.json")

    return entry


def _load_config(project_override: str | None) -> tuple[str, str, str, Credential]:
    """Return (org_url, project, area_path, credential)."""
    project_json = _find_up(".teamwork", "project.json")
    if project_json is None:
        raise _ConfigError(".teamwork/project.json not found walking up from cwd")

    try:
        data = json.loads(project_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise _ConfigError(f"cannot read {project_json}: {exc}") from exc

    if not isinstance(data, dict):
        raise _ConfigError(f"{project_json} must hold a JSON object")

    org = data.get("organization")
    if not org:
        raise _ConfigError("project.json missing 'organization'")

    entry = _select_entry(data.get("projects") or [], project_override)
    project = entry.get("name")
    team = entry.get("team")
    area_path = entry.get("areaPath") or (f"{project}\\{team}" if project and team else None)
    if not project or not area_path:
        raise _ConfigError(
            "project entry needs 'name' plus either 'areaPath' or 'team' (for the area path)"
        )

    tenant = data.get("tenant") or None
    return f"https://dev.azure.com/{org}", project, area_path, _credential(tenant)


def _az_token(tenant: str | None = None) -> str | None:
    """An Azure DevOps token from the engineer's ``az`` login, or ``None`` when there is none.

    ``tenant`` is the org's Entra tenant, from ``project.json``. Without it ``az`` uses its
    default tenant, which ADO refuses when that is not the org's tenant.

    ``az`` missing, not signed in, slow, or failing all mean "no az login": the caller falls
    back to ``ADO_PAT``. On Windows ``az`` is ``az.cmd``; ``shutil.which`` finds it.
    """
    az = shutil.which("az")
    if az is None:
        return None

    command = [az, "account", "get-access-token", "--resource", ADO_RESOURCE]
    if tenant:
        command += ["--tenant", tenant]
    command += ["--query", "accessToken", "-o", "tsv"]
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=AZ_TIMEOUT_SECONDS, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None

    token = done.stdout.strip()
    return token if done.returncode == 0 and token else None


def _credential(tenant: str | None = None) -> Credential:
    """The az login first, then ``ADO_PAT``. Raises ``_ConfigError`` when there is neither.

    When both exist, the PAT rides along as the az token's ``fallback``.
    """
    pat = os.environ.get("ADO_PAT")
    pat_credential = _pat_credential(pat) if pat else None
    token = _az_token(tenant)
    if token:
        return Credential("Bearer", token, "az", pat_credential)

    if pat_credential:
        return pat_credential

    raise _ConfigError(NO_CREDENTIAL)


# ---------------------------------------------------------------------------
# REST client
# ---------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: ADO answers a rejected PAT with a 302 to its sign-in page."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001, ARG002
        return None


def _is_credential_rejection(status: int, location: str, source: str = "ADO_PAT") -> bool:
    """True when ADO refused the credential instead of answering through the REST API.

    A bad PAT gets a 302 whose ``Location`` is the ``/_signin`` page. With
    ``Accept: application/json`` ADO can instead return 203 with that page as the body;
    203 is never a legitimate REST response from ADO. An az token ADO cannot use (one from
    another tenant: "identity has not been materialized") gets a 401 or 403 instead.
    """
    if source == "az" and status in (401, 403):
        return True

    return status == 203 or (300 <= status < 400 and "/_signin" in location)


class AdoClient:
    """The work-item PATCH calls, signed in with an az token or a PAT.

    A plain string ``token`` is a PAT, as before; a ``Credential`` says which scheme to use.
    """

    def __init__(self, org_url: str, project: str, token: str | Credential) -> None:
        # A project name may hold spaces or parentheses. Left unencoded, ADO's edge
        # answers with an HTML 502 instead of routing to the REST API.
        self._base = f"{org_url.rstrip('/')}/{quote(project, safe='')}/_apis"
        self._headers = {
            "Accept": "application/json",
            "Content-Type": "application/json-patch+json",
        }
        self._sign_in_with(token if isinstance(token, Credential) else _pat_credential(token))
        self._opener = urllib.request.build_opener(_NoRedirect)

    def _sign_in_with(self, credential: Credential) -> None:
        """Use ``credential`` for this request and every later one."""
        self._source = credential.source
        self._fallback = credential.fallback
        self._headers["Authorization"] = f"{credential.scheme} {credential.token}"

    def work_item_url(self, work_item_id: int) -> str:
        """The REST URL of a work item, as a relation link needs it."""
        return f"{self._base}/wit/workitems/{work_item_id}"

    def patch(self, path: str, body: list[dict[str, Any]]) -> dict[str, Any]:
        """Send a JSON Patch and return the parsed JSON body, or raise ``AdoRequestError``."""
        url = f"{self._base}{path}"
        status, location, text = self._send(f"{url}?api-version={API_VERSION}", body)
        if _is_credential_rejection(status, location, self._source) and self._fallback:
            # Nothing was written: ADO refused the request before it ran. Switch for good.
            self._sign_in_with(self._fallback)
            status, location, text = self._send(f"{url}?api-version={API_VERSION}", body)

        if _is_credential_rejection(status, location, self._source):
            raise AdoCredentialRejectedError(
                f"ADO rejected the {self._source} credential for {url} (HTTP {status}). "
                "For az, run `az login` with an account in this organization, and set "
                "`tenant` in .teamwork/project.json when az's default tenant is another one; "
                "for a PAT, it is likely expired, revoked, or issued for a different organization."
            )

        if not 200 <= status < 300:
            raise AdoRequestError(f"ADO REST returned {status} for {url}: {text[:500]}")

        try:
            data = json.loads(text)
        except ValueError as exc:
            raise AdoRequestError(f"ADO REST returned non-JSON for {url}: {text[:200]}") from exc

        if not isinstance(data, dict):
            raise AdoRequestError(f"ADO REST returned an unexpected body for {url}: {text[:200]}")

        return data

    def _send(self, url: str, body: list[dict[str, Any]]) -> tuple[int, str, str]:
        """PATCH ``body`` to ``url``. Returns (status, Location header, body text)."""
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), headers=self._headers, method="PATCH"
        )
        try:
            with self._opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                return (
                    response.status,
                    response.headers.get("Location", ""),
                    response.read().decode("utf-8", errors="replace"),
                )
        except urllib.error.HTTPError as exc:
            return (
                exc.code,
                exc.headers.get("Location", "") if exc.headers else "",
                exc.read().decode("utf-8", errors="replace"),
            )
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise AdoRequestError(f"Network error for {url}: {exc}") from exc


# ---------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------

CREATE_KEYS = {
    "action",
    "work_item_type",
    "title",
    "description",
    "acceptance_criteria",
    "repro_steps",
    "tags",
    "assigned_to",
    "parent_id",
}
UPDATE_KEYS = {
    "action",
    "id",
    "title",
    "description",
    "acceptance_criteria",
    "repro_steps",
    "assigned_to",
}


def _reject_unknown_keys(op: dict[str, Any], allowed: set[str]) -> None:
    unknown = sorted(set(op) - allowed)
    if unknown:
        raise AdoWriteError(
            f"{op.get('action')} does not support: {', '.join(unknown)} "
            f"(supported: {', '.join(sorted(allowed - {'action'}))})"
        )


def _markdown_field(op_name: str, field: str, markdown: str) -> list[dict[str, Any]]:
    """Set a prose field and mark it as Markdown, which is what makes it render."""
    return [
        {"op": op_name, "path": f"/fields/{field}", "value": markdown},
        {"op": "add", "path": f"/multilineFieldsFormat/{field}", "value": "markdown"},
    ]


def _create_patch(op: dict[str, Any], area_path: str, ado: AdoClient) -> list[dict[str, Any]]:
    title = op.get("title")
    if not title:
        raise AdoWriteError("create needs a 'title'")

    patch: list[dict[str, Any]] = [{"op": "add", "path": "/fields/System.Title", "value": title}]
    patch += _markdown_field("add", DESCRIPTION_FIELD, op.get("description", ""))
    patch.append({"op": "add", "path": "/fields/System.AreaPath", "value": area_path})

    if op.get("acceptance_criteria"):
        patch += _markdown_field("add", ACCEPTANCE_FIELD, op["acceptance_criteria"])

    if op.get("tags"):
        patch.append({"op": "add", "path": "/fields/System.Tags", "value": "; ".join(op["tags"])})

    if op.get("assigned_to") is not None:
        patch.append({"op": "add", "path": "/fields/System.AssignedTo", "value": op["assigned_to"]})

    if op.get("parent_id") is not None:
        patch.append(
            {
                "op": "add",
                "path": "/relations/-",
                "value": {"rel": PARENT_LINK, "url": ado.work_item_url(int(op["parent_id"]))},
            }
        )

    return patch


def _update_patch(op: dict[str, Any]) -> list[dict[str, Any]]:
    patch: list[dict[str, Any]] = []
    if op.get("description") is not None:
        patch += _markdown_field("replace", DESCRIPTION_FIELD, op["description"])

    if op.get("acceptance_criteria") is not None:
        patch += _markdown_field("replace", ACCEPTANCE_FIELD, op["acceptance_criteria"])

    if op.get("title") is not None:
        patch.append({"op": "replace", "path": "/fields/System.Title", "value": op["title"]})

    if op.get("assigned_to") is not None:
        patch.append(
            {"op": "replace", "path": "/fields/System.AssignedTo", "value": op["assigned_to"]}
        )

    return patch


def _ref(data: dict[str, Any]) -> tuple[int, str | None]:
    """The (id, web URL) of the work item in a response."""
    item_id = data.get("id")
    if not isinstance(item_id, int):
        raise AdoRequestError("ADO response missing integer 'id'")

    links = data.get("_links")
    web_url = links.get("html", {}).get("href") if isinstance(links, dict) else None
    return item_id, web_url


def _write_repro_steps(ado: AdoClient, work_item_id: int, markdown: str) -> dict[str, Any]:
    """Write ``Microsoft.VSTS.TCM.ReproSteps`` as Markdown, in its own request."""
    return ado.patch(
        f"/wit/workitems/{work_item_id}", _markdown_field("add", REPRO_FIELD, markdown)
    )


def _do_create(ado: AdoClient, op: dict[str, Any], area_path: str) -> dict[str, Any]:
    _reject_unknown_keys(op, CREATE_KEYS)
    work_item_type = quote(op.get("work_item_type", "User Story"), safe="")
    data = ado.patch(f"/wit/workitems/${work_item_type}", _create_patch(op, area_path, ado))
    item_id, web_url = _ref(data)
    result: dict[str, Any] = {"action": "create", "id": item_id, "web_url": web_url}

    repro = op.get("repro_steps")
    if repro is not None:
        try:
            _write_repro_steps(ado, item_id, repro)
        except Exception as exc:  # noqa: BLE001 - the item exists; keep its id in the result
            result["error"] = (
                f"created, but repro_steps was not written: {type(exc).__name__}: {exc}"
            )

    return result


def _do_update(ado: AdoClient, op: dict[str, Any]) -> dict[str, Any]:
    _reject_unknown_keys(op, UPDATE_KEYS)
    if "id" not in op:
        raise AdoWriteError("update needs the work item 'id'")

    work_item_id = int(op["id"])
    patch = _update_patch(op)
    repro = op.get("repro_steps")
    if not patch and repro is None:
        raise AdoWriteError("update called with no fields to update")

    result: dict[str, Any] = {"action": "update", "id": work_item_id, "web_url": None}
    if patch:
        item_id, web_url = _ref(ado.patch(f"/wit/workitems/{work_item_id}", patch))
        result.update(id=item_id, web_url=web_url)

    if repro is not None:
        try:
            data = _write_repro_steps(ado, work_item_id, repro)
        except Exception as exc:  # noqa: BLE001 - report it with the id
            result["error"] = f"repro_steps was not written: {type(exc).__name__}: {exc}"
        else:
            result["web_url"] = result["web_url"] or (
                data.get("_links", {}).get("html", {}).get("href")
            )

    return result


def _read_operations(input_path: str | None) -> list[dict[str, Any]]:
    """Parse the JSON spec into its list of operations, or raise ``_ConfigError``."""
    try:
        raw = (
            Path(input_path).read_text(encoding="utf-8")
            if input_path
            else sys.stdin.read()
        )
    except OSError as exc:
        raise _ConfigError(f"cannot read the spec: {exc}") from exc

    try:
        spec = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise _ConfigError(f"the spec is not valid JSON: {exc}") from exc

    operations = spec.get("operations") if isinstance(spec, dict) else None
    if not isinstance(operations, list) or not all(
        isinstance(op, dict) for op in operations
    ):
        raise _ConfigError('the spec must be an object: {"operations": [{...}, ...]}')

    return operations


def run_operations(
    ado: AdoClient, operations: list[dict[str, Any]], area_path: str
) -> list[dict[str, Any]]:
    """Attempt every operation and return one result each.

    A failure is recorded in that operation's result and the rest still run, so the ids
    of items already created are never lost (a retry would duplicate them).
    """
    results: list[dict[str, Any]] = []
    for op in operations:
        action = op.get("action")
        try:
            if action == "create":
                results.append(_do_create(ado, op, area_path))
            elif action == "update":
                results.append(_do_update(ado, op))
            else:
                raise AdoWriteError(f"unknown action {action!r}")
        except Exception as exc:  # noqa: BLE001 - recorded in this op's result
            results.append(
                {
                    "action": action,
                    "error": f"{type(exc).__name__}: {exc}",
                    "op": op.get("id") or op.get("title"),
                }
            )

    return results


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--input", help="JSON spec file (default: stdin)")
    parser.add_argument("--project", help="override the default project entry")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    _load_dotenv()
    try:
        operations = _read_operations(args.input)
        org_url, project, area_path, credential = _load_config(args.project)
    except _ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    ado = AdoClient(org_url=org_url, project=project, token=credential)
    results = run_operations(ado, operations, area_path)
    print(json.dumps({"results": results}, indent=2, default=str))
    return 0 if all("error" not in r for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
