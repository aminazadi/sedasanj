---
title: Shutdown¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/Shutdown/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Shutdown

### Synopsis

Raised when Asterisk is shutdown or restarted.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
