---
title: Testing policy
tags: [engineering, internal]
updated: 2026-03-09
---
Tests protect customers and must be reliable.

## Required tests
New code needs unit tests. Public API changes need contract tests. Code that touches money needs an end-to-end test.

## Coverage
Services must keep line coverage at or above 80 percent. The pipeline blocks merges that lower coverage by more than 1 point.

## Flaky tests
A test that fails randomly is quarantined within one day and fixed within one week, or it is deleted.
