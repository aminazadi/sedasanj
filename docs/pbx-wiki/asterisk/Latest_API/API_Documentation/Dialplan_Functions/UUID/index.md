---
title: UUID() - [func_uuid]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/UUID/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UUID() - [func\_uuid]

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

This documentation was generated from Asterisk branch 23 using version GIT
