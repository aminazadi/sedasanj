---
title: TOUPPER()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/TOUPPER/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TOUPPER()

### Synopsis

Convert string to all uppercase letters.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
