---
title: AMI_CLIENT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/AMI_CLIENT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AMI\_CLIENT()

### Synopsis

Checks attributes of manager accounts

### Since

11.0.0

### Description

Currently, the only supported parameter is "sessions" which will return the current number of active sessions for this AMI account.

### Syntax

```
AMI_CLIENT(loginname,field)
```

##### Arguments

- `loginname` - Login name, specified in manager.conf
- `field` - The manager account attribute to return

  - `sessions` - The number of sessions for this AMI account

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
