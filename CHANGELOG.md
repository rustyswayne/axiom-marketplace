# Changelog

Each plugin is versioned on its own (`plugins/{plugin}/.claude-plugin/plugin.json`). Newest entries first.

## axiom-ado

### 1.5.1 — 2026-12-22

- `story-author` calls its script by a path relative to its own folder, so it no longer relies on a variable only Claude Code fills in.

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

- Skills call the shared `scripts/` and `assets/` by a path relative to the skill's folder (`../../scripts/`), so they no longer rely on a variable only Claude Code fills in.

### 1.13.1 — 2026-12-22

- First release in the `axiom` marketplace.

## axiom-engineering

### 1.0.1 — 2026-12-22

- First release in the `axiom` marketplace.
