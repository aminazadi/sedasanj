---
title: FullyBooted - [builtin]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/FullyBooted/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FullyBooted - [builtin]

### Synopsis

Raised when all Asterisk initialization procedures have finished.

### Since

12.0.0

### Syntax

```
Event: FullyBooted
Status: <value>
Uptime: <value>
LastReload: <value>
```

##### Arguments

- `Status` - Informational message
- `Uptime` - Seconds since start
- `LastReload` - Seconds since last reload

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
