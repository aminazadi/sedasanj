---
title: MIN() - [func_math]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/MIN/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MIN() - [func\_math]

### Synopsis

Returns the minimum of two numbers.

### Since

16.19.0, 18.5.0

### Description

Returns the minimum of two numbers *num1* and *num2*.

Example: Sets the min variable equal to 4

```
same => n,Set(min=${MIN(7,4)})
```

### Syntax

```
MIN(num1,num2)
```

##### Arguments

- `num1`
- `num2`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
