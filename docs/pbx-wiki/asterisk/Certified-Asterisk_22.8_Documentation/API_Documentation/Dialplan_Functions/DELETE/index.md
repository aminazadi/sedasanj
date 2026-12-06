---
title: DELETE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DELETE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DELETE()

### Synopsis

Deletes a specified channel variable.

### Since

18.21.0, 20.6.0, 21.1.0

### Description

Delete the channel variable specified in *varname*. Will succeed if the channel variable exists or not.

### Syntax

```
DELETE(varname)
```

##### Arguments

- `varname` - Channel variable name

### See Also

- [Dialplan Functions GLOBAL\_DELETE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/GLOBAL_DELETE)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
