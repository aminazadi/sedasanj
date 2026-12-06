---
title: FreePBX Open Source - Blacklist and Privacy
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11894799/FreePBX+Open+Source+-+Blacklist+and+Privacy
system: freepbx
component: FreePBX Open Source - 15 Planned Changes and Features
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## Overview

There has been a lot of feedback from various places related to the blacklist module. I am putting this up as a scratchpad for what could be a next generation blacklist module. I think we may consider dumping the blacklist idea in favor of a gatekeeper module. People want both blacklists and white lists so incorporating these in to a single module makes sense.

## Sources

We currently use the asterisk DB to store our blacklist. It would be good to have multiple source options

- Legacy (AstDB)
- ODBC (Database)
- http(s)

## Features

- Global blacklist
- Global whitelist
- Per-trunk blacklist
- Per-trunk whitelist
- Per-user blacklist
- Per-user whitelist
- import/export (using json, import in to different source)
- Web management of lists

## Destinations

- Standard destinations registry
- Hangup
- Reject
- Ring-forever
- SIT
