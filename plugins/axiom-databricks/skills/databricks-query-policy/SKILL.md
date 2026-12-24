---
name: databricks-query-policy
description: "A solution's own Databricks query rules, layered on the official databricks skills: which profile and SQL warehouse the repo uses (.teamwork/databricks.json), the repo's query policies (restricted profiles, row limits, required filters, disallowed statements), and rules for sensitive query results. Use alongside the official databricks skills when running queries in a solution repo, setting up .teamwork/databricks.json, or asking which warehouse or profile to use. Activates for databricks.json, query policy, which warehouse, restricted profile, sensitive query results."
---

# Databricks Query Policy Skill

The rules a solution repo adds on top of the official `databricks` plugin when it queries Databricks. This skill does not run queries and does not teach the CLI. The official skills do that:

- `databricks:databricks-core` for the CLI, authentication, profile selection, and running SQL (`databricks experimental aitools tools query`)
- `databricks:databricks-data-discovery` for finding data and answering natural-language questions about it
- `databricks:databricks-dbsql` for SQL warehouse features and SQL syntax

If those skills are not installed, say so and tell the engineer to install the official `databricks` plugin (`claude plugin install databricks@claude-plugins-official --scope user`). Do not try to run queries from this skill alone.

## When to Use This Skill

Use it together with the official skills when:

- A query is about to run in a repo that has a `.teamwork/databricks.json`, to pick the profile and warehouse
- A repo has `.teamwork/workflows/databricks/query-policies.md`, or a query result is sensitive
- The engineer asks which warehouse, profile, or default catalog this solution uses
- The engineer wants to set up or change `.teamwork/databricks.json` (Setup Profile, below)

## Configuration: `.teamwork/databricks.json`

A solution that uses Databricks can keep a `.teamwork/databricks.json` that maps each environment to the SQL warehouse to use. The shape is in [`assets/databricks.json`](assets/databricks.json).

```json
{
  "profiles": {
    "dev": {
      "host": "https://adb-1234567890123456.7.azuredatabricks.net",
      "warehouseId": "abc123def456",
      "defaultCatalog": "main"
    },
    "prod": {
      "host": "https://adb-6543210987654321.3.azuredatabricks.net",
      "warehouseId": "xyz789ghi012",
      "defaultCatalog": "main"
    }
  },
  "defaultProfile": "dev"
}
```

| Field | Required | Description |
|---|---|---|
| `profiles` | Yes | Object keyed by the team's name for the environment (`dev`, `prod`) |
| `profiles.{name}.host` | No, but Setup Profile always writes it | The workspace URL. It is how the skill finds each engineer's own profile for this workspace |
| `profiles.{name}.warehouseId` | Yes | SQL warehouse ID to run queries on |
| `profiles.{name}.defaultCatalog` | No | Unity Catalog catalog to use when a table name has none |
| `defaultProfile` | Yes | The entry to recommend first |

The file is shared, but profile names in `~/.databrickscfg` are personal: one engineer's `dev` is another's `hc-dev`. So the entry name is the team's environment name, and `host` is what links an entry to whichever local profile points at that workspace. Where an engineer can, they name their own profile like the entry. The file holds workspace URLs, warehouse IDs, and catalog names, never tokens.

Other tools in a solution may read this file by profile name (`profiles.{name}.warehouseId` and `defaultProfile`). `host` is an extra key they ignore, so adding it breaks nothing.

### No config file

Without `.teamwork/databricks.json` the skill does not block the query. Offer these, and let the engineer choose:

1. **One-off pick, nothing written.** After the profile is confirmed, list the warehouses (`databricks warehouses list --profile {profile}`), let the engineer choose one, use it for this session only, and say that nothing was saved
2. **Setup Profile**, to save the choice for everyone
3. **The official skills' own default** warehouse, if the engineer wants that (`databricks experimental aitools tools get-default-warehouse`)

The data-sensitivity rules and any query policies below still apply in every case.

### Choosing the profile and warehouse

The official `databricks:databricks-core` skill says to **never auto-select a profile**: list the profiles, show all of them, and let the engineer choose. That rule wins. Use the config this way:

1. List the engineer's profiles with `databricks auth profiles`, which shows each profile's name and workspace URL
2. Find the recommended entry (`defaultProfile`). Its local profile is the one with the same name, or, when there is none, the one or more whose workspace URL matches the entry's `host` (compare in lowercase, without a trailing slash). If several match, show them all
3. Put that profile first and mark it as this solution's recommended one. Do not run anything on it until the engineer confirms
4. If no local profile has the entry's name or host, say so, name the workspace (`host`), and send the engineer to `databricks:databricks-core` to log in to that workspace. Never create the profile yourself
5. If the engineer picks a local profile that matches no entry (by name or host), say so and offer Setup Profile to add it. Do not borrow another entry's warehouse
6. Use the matching entry's `warehouseId`. Pass the profile with `--profile` on every command, because each Bash command runs in its own shell

Run the query with the official skills' commands. If one accepts a warehouse option, give it the `warehouseId` from here (check `--help`); if it does not, say which warehouse you are assuming.

### Which catalog applies

For a table name with no catalog, use the first of these that is set:

1. A catalog written in the statement itself
2. The default catalog in `.teamwork/workflows/databricks/query-policies.md`, if it sets one
3. `defaultCatalog` on the matching entry in `.teamwork/databricks.json`
4. None: ask the engineer, and do not guess

State the catalog you used when you show results.

## Setup Profile

Use when the engineer wants to save a profile, or when `.teamwork/databricks.json` does not exist. It has two modes:

- **Write mode** (the default): collect and check the values, then show the file and write it
- **Collect-only mode**: collect and check the values, then return the finished file content and **write nothing**. `axiom-repos:init-solution` calls this mode, because it writes every `.teamwork` file in one approved step

Steps:

1. **Profile.** Run `databricks auth profiles` and have the engineer choose one. If the right one is not there, stop and send the engineer to `databricks:databricks-core` (or `/databricks:setup`) to create it. This skill never creates a profile and never edits `~/.databrickscfg`. Note the profile's workspace URL: it becomes `host`
2. **Entry name.** Ask for the team's name for this environment (`dev`, `prod`). Suggest the profile's own name when it is already one the team uses. If the entry exists, tell the engineer and ask before changing it
3. **Warehouse.** Offer `databricks warehouses list --profile {profile}` and let the engineer choose, or paste an ID. Ask for the optional default catalog
4. **Check the warehouse before anything is written.** Run `databricks api get /api/2.0/sql/warehouses/{warehouseId} --profile {profile}` and read the result:

   | Result | Meaning | Action |
   |---|---|---|
   | `RUNNING` | Valid and ready | Continue |
   | `STOPPED`, `STARTING`, `STOPPING` | Valid, not ready | Continue, and say the warehouse is not running. Do not start it (see "Starting a stopped warehouse") |
   | `DELETING`, `DELETED` | Invalid | Do not save it. Go back to step 3 |
   | HTTP 403 | The profile cannot access it | Do not save it. Say so, and go back to step 3 or to step 1 |
   | HTTP 404 | The ID is wrong | Do not save it. Go back to step 3 |

5. **Compose the file.** Start from the shape in [`assets/databricks.json`](assets/databricks.json) or from the existing file. The result must contain no `<...>` placeholder text: remove the template's placeholder entry and `defaultProfile` value, and put in the real entry and its name. Set `defaultProfile` to this entry when the file had none, or when the placeholder was the only value. Never touch another entry
6. **Write mode:** show the composed file, and write it only after the engineer approves. **Collect-only mode:** return the composed content to the caller and stop

The engineer commits `.teamwork/databricks.json`.

## Starting a stopped warehouse

Starting a SQL warehouse costs money. Ask the engineer to confirm before you start a stopped one, naming the warehouse and the profile. The official skills show how to start it; this skill only adds the confirmation.

## Data sensitivity

Query results can hold PII, financial, or other sensitive data.

- Do **not** put query results in committed files, commit messages, PR descriptions, or work item updates, unless the engineer explicitly asks
- Show results in chat by default. Write them to a file only when the engineer asks, and only to a path that cannot be committed
- Where to save: a folder **outside the repo** (for example the system temp folder) is the default. If the engineer wants a path inside the repo, check it first with `git check-ignore -q {path}`, and use it only if the check passes. Never use `.teamwork/`, because that folder is committed
- Warn the engineer that a saved file holds sensitive data and where it is

## Query policies (solution override)

If `.teamwork/workflows/databricks/query-policies.md` exists in the repo, read it before the first query and apply it on top of the defaults here. It is optional, and a solution adds it only when it needs rules such as:

- **Restrictions** that can only make a query stricter: restricted profiles (for example, "always confirm before querying prod"), a row limit on results, required `WHERE` clauses or filters, and disallowed statements (for example, no DDL)
- **A default catalog or schema**, which is a default and not a restriction. It follows the order in "Which catalog applies"

A restriction always applies. If one conflicts with what the engineer just asked for, say which rule applies and ask how to proceed. Do not skip it. If the file does not exist, use the defaults in this skill.
