---
title: UUID()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/UUID/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UUID()

### Synopsis

Generates an UUID.

### Description

Returns a version 4 (random) Universally Unique Identifier (UUID) as a string.

Example: Generate an UUID

```
same => n,Set(uuid=${UUID()})
```

### Syntax

```
UUID()
```

##### Arguments

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
