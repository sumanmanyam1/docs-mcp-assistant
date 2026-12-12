---
title: Code review guidelines
tags: [engineering, internal]
updated: 2026-02-03
---
Every change to main needs at least one approving review.

## Author duties
Keep pull requests under 400 changed lines, describe the why and link the ticket. Add tests for new behaviour.

## Reviewer duties
Reply within one working day. Check correctness, security and clarity before style. Mark comments as blocking or optional.

## Merging
Squash merge after the pipeline is green. The author merges, not the reviewer.
