---
title: TOUPPER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TOUPPER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
