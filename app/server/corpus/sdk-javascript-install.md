---
title: JavaScript SDK installation
tags: [sdk, public]
updated: 2026-05-15
---
The JavaScript SDK works in Node.js 18 or later and in modern edge runtimes.

## Install
Run `npm install @relay/sdk`. The SDK ships its own TypeScript types.

## First request
Create a client with `new Relay({ apiKey: process.env.RELAY_API_KEY })` and call `await relay.projects.list()`.

## Browser use
The SDK refuses to run in a browser with a secret key. Call Relay from your server and expose only your own endpoints to the browser.
