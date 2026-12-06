---
title: Unload - [builtin]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/Unload/
system: asterisk
component: Latest_API
version: all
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

This documentation was generated from Asterisk branch 23 using version GIT
