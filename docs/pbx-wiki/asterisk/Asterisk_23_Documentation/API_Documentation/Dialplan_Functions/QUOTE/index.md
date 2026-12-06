---
title: QUOTE() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/QUOTE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QUOTE() - [func\_strings]

### Synopsis

Quotes a given string, escaping embedded quotes as necessary

### Since

1.4.0

### Description

Example: ${QUOTE(ab"c"de)} will return ""ab\"c\"de""

### Syntax

```
QUOTE(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
