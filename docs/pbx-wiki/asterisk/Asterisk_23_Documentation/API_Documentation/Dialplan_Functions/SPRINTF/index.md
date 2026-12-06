---
title: SPRINTF() - [func_sprintf]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/SPRINTF/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SPRINTF() - [func\_sprintf]

### Synopsis

Format a variable according to a format string.

### Since

1.6.1.0

### Description

Parses the format string specified and returns a string matching that format. Supports most options found in *sprintf(3)*. Returns a shortened string if a format specifier is not recognized.

### Syntax

```
SPRINTF(format,arg1,arg2[,...],argN)
```

##### Arguments

- `format`
- `arg1`
- `arg2`
- `argN`

### See Also

- {{sprintf(3)}}

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
