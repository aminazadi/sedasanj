---
title: Reload - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/Reload/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Reload - [builtin]

### Synopsis

Raised when a module has been reloaded in Asterisk.

### Since

12.0.0

### Syntax

```
Event: Reload
Module: <value>
Status: <value>
```

##### Arguments

- `Module` - The name of the module that was reloaded, or 'All' if all modules were reloaded
- `Status` - The numeric status code denoting the success or failure of the reload request.

  - `0` - Success
  - `1` - Request queued
  - `2` - Module not found
  - `3` - Error
  - `4` - Reload already in progress
  - `5` - Module uninitialized
  - `6` - Reload not supported

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
