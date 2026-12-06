---
title: UUID() - [func_uuid]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/UUID/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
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

This documentation was generated from Asterisk branch 20 using version GIT
