---
title: TOLOWER()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/TOLOWER/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TOLOWER()

### Synopsis

Convert string to all lowercase letters.

### Since

1.6.0

### Description

Example: Prints example

```
exten => s,1,NoOp(${TOLOWER(Example)})
```

### Syntax

```
TOLOWER(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
