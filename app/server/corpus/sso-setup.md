---
title: Single sign-on setup
tags: [accounts, security, public]
updated: 2026-05-20
---
Single sign-on is available on the Scale plan through SAML 2.0.

## Configuring SAML
Under Settings, then Security, choose SAML and paste your identity provider metadata URL. Map the `email` attribute and optionally the `groups` attribute.

## Enforcing SSO
After a successful test login you can require SSO for all members. Owners keep a break-glass password login that you can disable.

## Provisioning
SCIM provisioning is not supported yet. Add and remove members through the dashboard or the API.
