---
title: TOLOWER()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/TOLOWER/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TOLOWER()

### Synopsis

Convert string to all lowercase letters.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
