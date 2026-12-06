---
title: STACK_PEEK()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/STACK_PEEK/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STACK\_PEEK()

### Synopsis

View info about the location which called Gosub

### Since

1.8.11.0, 10.3.0

### Description

Read the calling 'c'ontext, 'e'xtension, 'p'riority, or 'l'abel, as specified by *which*, by going up *n* frames in the Gosub stack. If *suppress* is true, then if the number of available stack frames is exceeded, then no error message will be printed.

### Syntax

```
STACK_PEEK(n,which[,suppress])
```

##### Arguments

- `n`
- `which`
- `suppress`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
