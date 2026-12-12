---
title: Exporting your data
tags: [data, public]
updated: 2026-03-14
---
You can export your data at any time.

## Self-service export
Under Settings, then Data, choose Export. Relay prepares a ZIP file with JSON lines and emails a link that stays valid for 48 hours.

## Export size
Exports above 5 GB are split into several files. A large export can take up to 6 hours.

## API export
Use `POST /v1/exports` for automated exports and poll `GET /v1/exports/{id}` until the status is `ready`.
