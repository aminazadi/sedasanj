---
title: REGEX()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/REGEX/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REGEX()

### Synopsis

Check string against a regular expression.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
