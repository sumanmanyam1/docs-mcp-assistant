---
title: Logging standards
tags: [engineering, internal]
updated: 2026-03-22
---
Logs are structured JSON written to standard output.

## Required fields
Every line carries `timestamp`, `level`, `service`, `request_id` and `message`. Use the levels `debug`, `info`, `warn` and `error` only.

## What not to log
Never log API keys, passwords, card numbers or request bodies. Log the customer account id instead of the email address.

## Retention
Application logs are kept 30 days in the log platform and then archived for one year.
