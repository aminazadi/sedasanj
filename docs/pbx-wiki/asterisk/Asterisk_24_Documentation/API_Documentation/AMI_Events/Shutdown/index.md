---
title: Shutdown - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/Shutdown/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Shutdown - [builtin]

### Synopsis

Raised when Asterisk is shutdown or restarted.

### Since

12.0.0

### Syntax

```
Event: Shutdown
Shutdown: <value>
Restart: <value>
```

##### Arguments

- `Shutdown` - Whether the shutdown is proceeding cleanly (all channels were hungup successfully) or uncleanly (channels will be terminated)

  - `Uncleanly`
  - `Cleanly`
- `Restart` - Whether or not a restart will occur.

  - `True`
  - `False`

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
