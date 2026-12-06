---
title: STRFTIME() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/STRFTIME/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STRFTIME() - [func\_strings]

### Synopsis

Returns the current date/time in the specified format.

### Since

1.2.0

### Description

STRFTIME supports all of the same formats as the underlying C function *strftime(3)*. It also supports the following format: '%[n]q' - fractions of a second, with leading zeros.

Example: '%3q' will give milliseconds and '%1q' will give tenths of a second. The default is set at milliseconds (n=3). The common case is to use it in combination with %S, as in '%S.%3q'.

### Syntax

```
STRFTIME(epoch,timezone,format)
```

##### Arguments

- `epoch`
- `timezone`
- `format`

### See Also

- {{strftime(3)}}

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
