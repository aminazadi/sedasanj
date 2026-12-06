---
title: KEYPADHASH()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/KEYPADHASH/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
