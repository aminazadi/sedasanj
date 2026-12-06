---
title: ModuleCheck - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/ModuleCheck/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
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

- [AMI Actions ModuleLoad](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/ModuleLoad)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
