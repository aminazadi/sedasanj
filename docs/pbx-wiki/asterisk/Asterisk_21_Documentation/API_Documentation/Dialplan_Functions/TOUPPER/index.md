---
title: TOUPPER()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/TOUPPER/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TOUPPER()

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

This documentation was generated from Asterisk branch 21 using version GIT
