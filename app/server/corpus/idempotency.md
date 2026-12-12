---
title: Idempotent requests
tags: [api, public]
updated: 2026-02-11
---
Idempotency keys let you retry a write without creating duplicates.

## Sending a key
Add the header `Idempotency-Key` with a unique string, for example a UUID, to any POST request. Keys can be up to 255 characters.

## How long keys last
Relay stores the first response for a key for 24 hours and returns it for later requests with the same key and the same parameters.

## Conflicts
Reusing a key with different parameters returns HTTP 409 with the code `idempotency_conflict`.
