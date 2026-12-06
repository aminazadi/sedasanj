---
title: KEYPADHASH()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/KEYPADHASH/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# KEYPADHASH()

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

This documentation was generated from Asterisk branch 21 using version GIT
