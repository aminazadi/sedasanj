---
title: LOCAL_PEEK()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOCAL_PEEK/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LOCAL\_PEEK()

### Synopsis

Retrieve variables hidden by the local gosub stack frame.

### Since

1.6.1.0

### Description

Read a variable *varname* hidden by *n* levels of gosub stack frames. Note that ${LOCAL\_PEEK(0,foo)} is the same as **foo**, since the value of *n* peeks under 0 levels of stack frames; in other words, 0 is the current level. If *n* exceeds the available number of stack frames, then an empty string is returned.

### Syntax

```
LOCAL_PEEK(n,varname)
```

##### Arguments

- `n`
- `varname`

### See Also

- [Dialplan Applications Gosub](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications GosubIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/GosubIf)
- [Dialplan Applications Return](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Return)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
