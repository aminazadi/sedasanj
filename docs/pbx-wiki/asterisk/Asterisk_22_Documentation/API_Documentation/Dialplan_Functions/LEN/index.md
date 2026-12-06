---
title: LEN() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/LEN/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LEN() - [func\_strings]

### Synopsis

Return the length of the string given.

### Since

1.2.0

### Description

Example: Prints 7

```
exten => s,1,NoOp(${LEN(example)})
```

### Syntax

```
LEN(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
