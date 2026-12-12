---
title: Python SDK installation
tags: [sdk, public]
updated: 2026-05-15
---
The official Python SDK supports Python 3.9 and later.

## Install
Run `pip install relay-sdk`. The package name on PyPI is `relay-sdk` and the import name is `relay`.

## First request
Create a client with `relay.Client(api_key=os.environ["RELAY_API_KEY"])` and call `client.projects.list()`.

## Timeouts and retries
The client times out after 30 seconds by default and retries idempotent calls twice. Change both with the `timeout` and `max_retries` arguments.
