---
title: Reload - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/Reload/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Reload - [builtin]

### Synopsis

Send a reload event.

### Since

1.6.0

### Description

Send a reload event.

### Syntax

```
Action: Reload
ActionID: <value>
Module: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Module` - Name of the module to reload.

### See Also

- [AMI Actions ModuleLoad](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ModuleLoad)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
