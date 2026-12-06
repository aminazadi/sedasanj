---
title: Unload¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/Unload/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Unload

### Synopsis

Raised when a module has been unloaded in Asterisk.

### Syntax

```
Event: Unload
Module: <value>
Status: <value>
```

##### Arguments

- `Module` - The name of the module that was unloaded
- `Status` - The result of the unload request.

  - `Success` - Module unloaded successfully

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
