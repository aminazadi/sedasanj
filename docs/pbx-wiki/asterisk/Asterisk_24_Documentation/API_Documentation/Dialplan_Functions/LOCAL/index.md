---
title: LOCAL() - [app_stack]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/LOCAL/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LOCAL() - [app\_stack]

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

- [Dialplan Applications Gosub](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications GosubIf](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/GosubIf)
- [Dialplan Applications Return](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Return)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
