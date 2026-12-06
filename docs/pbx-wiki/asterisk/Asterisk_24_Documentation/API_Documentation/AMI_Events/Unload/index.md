---
title: Unload - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/Unload/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Unload - [builtin]

### Synopsis

Raised when a module has been unloaded in Asterisk.

### Since

16.0.0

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

This documentation was generated from Asterisk branch 24 using version GIT
