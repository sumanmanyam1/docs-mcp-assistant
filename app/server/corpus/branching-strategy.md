---
title: Branching strategy
tags: [engineering, internal]
updated: 2026-02-03
---
Relay uses trunk-based development.

## Branches
Create short-lived branches from main named `<initials>/<ticket>-<summary>`. Delete the branch after merge.

## Releases
Main is always deployable. Releases are tags on main created by the pipeline, never long-lived release branches.

## Hotfixes
Fix on main and deploy through the normal pipeline. Skip staging approval only with the approval of the on-call engineering manager.
