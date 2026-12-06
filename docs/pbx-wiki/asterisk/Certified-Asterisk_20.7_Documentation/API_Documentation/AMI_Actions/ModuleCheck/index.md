---
title: ModuleCheck¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ModuleCheck/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ModuleCheck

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

- [AMI Actions ModuleLoad](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ModuleLoad)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
