---
title: ABS() - [func_math]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/ABS/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ABS() - [func\_math]

### Synopsis

Returns absolute value of a number.

### Since

16.19.0, 18.5.0

### Description

Returns the absolute value of a number *num*.

Example: Sets the absval variable equal to 13

```
same => n,Set(absval=${ABS(-13)})
```

### Syntax

```
ABS(num)
```

##### Arguments

- `num`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
