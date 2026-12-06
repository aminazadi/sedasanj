---
title: KEYPADHASH() - [func_strings]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/KEYPADHASH/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# KEYPADHASH() - [func\_strings]

### Synopsis

Hash the letters in string into equivalent keypad numbers.

### Since

1.4.0

### Description

Example: Returns 537

```
exten => s,1,Return(${KEYPADHASH(Les)})
```

### Syntax

```
KEYPADHASH(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
