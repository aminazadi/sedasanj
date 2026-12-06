---
title: Reload¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Reload/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Reload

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

- [AMI Actions ModuleLoad](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ModuleLoad)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
