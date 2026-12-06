---
title: Load - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/Load/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Load - [builtin]

### Synopsis

Raised when a module has been loaded in Asterisk.

### Since

16.0.0

### Syntax

```
Event: Load
Module: <value>
Status: <value>
```

##### Arguments

- `Module` - The name of the module that was loaded
- `Status` - The result of the load request.

  - `Failure` - Module could not be loaded properly
  - `Success` - Module loaded and configured
  - `Decline` - Module is not configured

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
