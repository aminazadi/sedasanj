---
title: AMI_CLIENT() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/AMI_CLIENT/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AMI\_CLIENT() - [builtin]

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

This documentation was generated from Asterisk branch 22 using version GIT
