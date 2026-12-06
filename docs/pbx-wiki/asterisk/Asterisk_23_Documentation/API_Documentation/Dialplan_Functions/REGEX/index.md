---
title: REGEX() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REGEX/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REGEX() - [func\_strings]

### Synopsis

Check string against a regular expression.

### Since

1.2.0

### Description

Return '1' on regular expression match or '0' otherwise

Please note that the space following the double quotes separating the regex from the data is optional and if present, is skipped. If a space is desired at the beginning of the data, then put two spaces there; the second will not be skipped.

### Syntax

```
REGEX("regular expression" string)
```

##### Arguments

- `"regular expression"`
- `string`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
