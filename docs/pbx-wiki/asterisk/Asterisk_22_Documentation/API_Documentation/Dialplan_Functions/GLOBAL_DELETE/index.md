---
title: GLOBAL_DELETE() - [func_global]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/GLOBAL_DELETE/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GLOBAL\_DELETE() - [func\_global]

### Synopsis

Deletes a specified global variable.

### Since

18.21.0, 20.6.0, 21.1.0

### Description

Delete the global variable specified in *varname*. Will succeed if the global variable exists or not.

### Syntax

```
GLOBAL_DELETE(varname)
```

##### Arguments

- `varname` - Global variable name

### See Also

- [Dialplan Functions GLOBAL](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/GLOBAL)
- [Dialplan Functions DELETE](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/DELETE)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
