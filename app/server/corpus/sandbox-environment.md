---
title: Sandbox environment
tags: [sandbox, public]
updated: 2026-04-08
---
The sandbox is a free copy of the API for development and tests.

## Using the sandbox
Use keys that start with `rl_test_`. The base URL is the same, and the key decides whether a request hits the sandbox or production.

## Test data
Sandbox data is wiped every Sunday at 03:00 UTC. Invoices created there are never charged and webhooks are delivered normally.

## Limits
Sandbox keys are limited to 30 requests per minute and cannot create more than 5 projects.
