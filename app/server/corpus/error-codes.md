---
title: Error codes
tags: [api, public]
updated: 2026-05-02
---
Errors return a JSON body with `error.code`, `error.message` and `request_id`.

## Client errors
400 `invalid_request` means a parameter is wrong. 401 `auth_missing` means no credentials. 403 `scope_denied` means the key lacks a scope. 404 `not_found` means the object does not exist. 409 `idempotency_conflict` means the same idempotency key was used with different parameters. 429 `rate_limited` means you hit the rate limit.

## Server errors
500 `internal_error` and 503 `unavailable` are safe to retry. Quote the `request_id` when you contact support.
