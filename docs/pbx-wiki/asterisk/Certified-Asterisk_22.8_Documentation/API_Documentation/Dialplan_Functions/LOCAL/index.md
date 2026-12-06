---
title: LOCAL()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOCAL/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LOCAL()

### Synopsis

Manage variables local to the gosub stack frame.

### Since

1.6.1.0

### Description

Read and write a variable local to the gosub stack frame, once we Return() it will be lost (or it will go back to whatever value it had before the Gosub()).

### Syntax

```
LOCAL(varname)
```

##### Arguments

- `varname`

### See Also

- [Dialplan Applications Gosub](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications GosubIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/GosubIf)
- [Dialplan Applications Return](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Return)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
