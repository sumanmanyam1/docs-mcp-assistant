---
title: Deploy process
tags: [engineering, internal]
updated: 2026-05-28
---
All services deploy through the pipeline, never from a laptop.

## Pipeline stages
A merge to main runs tests, builds an image, deploys to staging, runs smoke tests and waits for approval before production.

## Deploy windows
Production deploys are allowed Monday to Thursday between 09:00 and 16:00 UTC. There is a deploy freeze on Fridays and during the last week of each quarter.

## Canary
Production rollout starts with 5 percent of traffic for 15 minutes and is promoted automatically when the error rate stays under 1 percent.
