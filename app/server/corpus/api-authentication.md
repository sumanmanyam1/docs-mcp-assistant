---
title: API authentication
tags: [security, api, public]
updated: 2026-05-02
---
Every request to the Relay API must carry credentials in the Authorization header.

## Bearer keys
Send `Authorization: Bearer <key>`. Keys start with `rl_live_` for production and `rl_test_` for the sandbox. A missing or malformed header returns HTTP 401 with the error code `auth_missing`.

## Scopes
A key has one or more scopes: `read`, `write` and `admin`. A request that needs a scope the key lacks returns HTTP 403 with the code `scope_denied`.

## Key storage
Never put keys in client-side code or in source control. Use a secrets manager or environment variables.
