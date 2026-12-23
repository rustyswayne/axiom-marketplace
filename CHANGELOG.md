# Changelog

Each plugin is versioned on its own (`plugins/{plugin}/.claude-plugin/plugin.json`). Newest entries first.

## axiom-ado

### 1.6.0 — 2026-12-22

- `init-solution` sets up GitHub and Azure DevOps repositories and previews changes before writing them.
- Workflow skills check the configured provider before contacting a repository service. Existing Azure DevOps settings still work through `organization`.
- Setup keeps a saved provider when the remote host differs. Vault linking works without provider sign-in, and workflows find shared settings in parent directories.

### 1.5.1 — 2026-12-22

- `story-author` calls its script as `<skill-dir>/scripts/...`, which the agent replaces with the skill's folder. It no longer relies on a variable only Claude Code fills in, and the command cannot run a solution repo's script by mistake.

### 1.5.0 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-comms

### 1.1.2 — 2026-12-22

- The `comms` skill lists its files by relative path. The session hook is unchanged.

### 1.1.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-databricks

### 1.0.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-design

### 1.13.2 — 2026-12-22

- Skills call the shared `scripts/` and `assets/` as `<skill-dir>/../../...`, which the agent replaces with the skill's folder. They no longer rely on a variable only Claude Code fills in, and a command cannot resolve against the working folder.

### 1.13.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-engineering

### 1.0.1 — 2026-12-22

- First release in the `axiom` marketplace.
