---
title: Shutdown¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/Shutdown/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Shutdown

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
