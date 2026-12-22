---
type: part
status: accepted
summary: A rule holds an item, a unit, and a threshold; a check every 10 minutes raises one alert per rule that is crossed.
parent: "[[supply-alerts]]"
created: 2026-11-18
tags: [area/alerts]
---

# Supply alerts: rules

## TL;DR
- A rule is an item, a unit, and a threshold.
- A check runs every 10 minutes and raises one open alert per crossed rule.

## Design
Rules are stored per unit. An alert stays open until someone closes it; a crossed rule with an open alert raises nothing new.

## Acceptance
- [ ] A crossed threshold raises exactly one open alert.
- [ ] A unit admin can add, change, and remove a rule.
