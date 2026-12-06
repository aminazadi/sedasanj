---
title: MAX() - [func_math]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/MAX/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MAX() - [func\_math]

### Synopsis

Returns the maximum of two numbers.

### Since

16.19.0, 18.5.0

### Description

Returns the maximum of two numbers *num1* and *num2*.

Example: Sets the max variable equal to 13

```
same => n,Set(max=${MAX(4,7)})
```

### Syntax

```
MAX(num1,num2)
```

##### Arguments

- `num1`
- `num2`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
