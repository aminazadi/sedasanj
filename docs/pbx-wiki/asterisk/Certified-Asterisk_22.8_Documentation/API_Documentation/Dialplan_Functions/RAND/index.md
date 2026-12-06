---
title: RAND()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/RAND/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RAND()

### Synopsis

Choose a random number in a range.

### Since

1.4.0

### Description

Choose a random number between *min* and *max*. *min* defaults to '0', if not specified, while *max* defaults to 'RAND\_MAX' (2147483647 on many systems).

Example: Set random number between 1 and 8, inclusive

```
exten => s,1,Set(junky=${RAND(1,8)})
```

### Syntax

```
RAND(min,max)
```

##### Arguments

- `min`
- `max`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
