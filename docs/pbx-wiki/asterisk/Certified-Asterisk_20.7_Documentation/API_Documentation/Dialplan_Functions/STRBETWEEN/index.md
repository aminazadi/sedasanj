---
title: STRBETWEEN()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/STRBETWEEN/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STRBETWEEN()

### Synopsis

Inserts a substring between each character in a string.

### Since

16.21.0, 18.7.0, 19.0.0

### Description

Inserts a substring *find-string* between each character in *varname*.

Note

The replacement only occurs in the output. The original variable is not altered.

Example: Add half-second pause between dialed digits

```
same => n,Set(digits=5551212)
same => n,SendDTMF(${STRBETWEEN(digits,w)) ; this will send 5w5w5w1w2w1w2
```

### Syntax

```
STRBETWEEN(varname,insert-string)
```

##### Arguments

- `varname`
- `insert-string`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
