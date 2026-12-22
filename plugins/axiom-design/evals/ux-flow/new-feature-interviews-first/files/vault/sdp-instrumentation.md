---
tags:
  - type/project
---

# sdp-instrumentation

**Repo:** `sdp_instrumentation/project/` (git root; this vault is not under source control)  
**Vault:** `sdp_instrumentation/design-docs/`, reached from the repo through `$DESIGN_DOCS_VAULT`

A multi-tenant data staging platform on Databricks: source systems to a conformed staging model, through a declarative engine (`engine/`), Spark Declarative Pipelines (`pipeline/`), and content packs compiled to sealed manifests. The repo holds the code, schemas, spikes, POC, and demo. This vault holds the design documents and ADRs.

## Where things live

- [[Design Status]] — every design document and its status
- [[All ADRs]] — every ADR by number and by topic, plus the next available number
- `project/docs/decisions/` — verbatim copies of Accepted ADRs, for readers of the repo
- `project/spikes/` — spike write-ups and numbered findings (`F-nn`), cited from designs and ADRs
- `project/TASKS.md` — open decisions (`D-nn`) and work tracking

## Reading order

The designs were written to be read in their original repo numbering. Start with [[2026-08-01-staging-platform-design]] and [[2026-08-01-model-versioning]], then [[2026-08-03-architecture-assessment]], which explains why [[2026-08-03-enrichment-and-ports]] through [[2026-08-03-spike-plan]] exist. The rest extend specific parts.

## Migration note

On 2026-10-11 the contents of `project/docs/` moved into this vault. Design docs were renamed `YYYY-MM-DD-{slug}`, and the "Formerly" column in [[Design Status]] maps each to its old `docs/NN-*.md` path, which the code still cites. ADRs kept their four-digit numbers and slugs (`docs/decisions/0062-…` → `ADRs/ADR-0062-…`). Content was carried over unchanged apart from three things: hard-wrapped prose was joined onto one line, ADR and doc references became aliased wikilinks with the same display text, and the template's metadata, Related Documents, and Status History sections were added.
