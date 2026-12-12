---
title: Pagination
tags: [api, public]
updated: 2026-02-11
---
List endpoints return results in pages using cursors.

## Cursor parameters
Pass `limit` (1 to 100, default 20) and `starting_after` with the id of the last object you received. Offset pagination is not supported.

## Response shape
A page contains `data`, an array of objects, and `has_more`, a boolean. When `has_more` is false you have reached the end.

## Consistency
Cursors stay valid when new objects are created, so you will not see duplicates while paging through a list that is growing.
