---
title: TOUPPER() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/TOUPPER/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TOUPPER() - [func\_strings]

### Synopsis

Convert string to all uppercase letters.

### Since

1.6.0

### Description

Example: Prints EXAMPLE

```
exten => s,1,NoOp(${TOUPPER(Example)})
```

### Syntax

```
TOUPPER(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
