---
title: SPRINTF()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SPRINTF/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SPRINTF()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
