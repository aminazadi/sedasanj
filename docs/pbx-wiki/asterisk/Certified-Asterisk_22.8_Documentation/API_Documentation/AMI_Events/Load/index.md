---
title: Load¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/Load/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Load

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
