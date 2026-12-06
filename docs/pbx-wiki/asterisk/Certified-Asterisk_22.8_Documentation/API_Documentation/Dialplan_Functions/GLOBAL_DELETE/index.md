---
title: GLOBAL_DELETE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/GLOBAL_DELETE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GLOBAL\_DELETE()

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

- [Dialplan Functions GLOBAL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/GLOBAL)
- [Dialplan Functions DELETE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DELETE)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
