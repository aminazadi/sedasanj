---
title: ModuleCheck - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ModuleCheck/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ModuleCheck - [builtin]

### Synopsis

Check if module is loaded.

### Since

1.6.0

### Description

Checks if Asterisk module is loaded. Will return Success/Failure. An empty Version header is also returned (which doesn't contain the module revision number).

### Syntax

```
Action: ModuleCheck
ActionID: <value>
Module: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Module` - Asterisk module name (not including extension).

### See Also

- [AMI Actions ModuleLoad](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ModuleLoad)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
