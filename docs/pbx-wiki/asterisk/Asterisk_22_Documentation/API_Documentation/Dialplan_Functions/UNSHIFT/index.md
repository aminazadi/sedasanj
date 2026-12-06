---
title: UNSHIFT() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/UNSHIFT/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UNSHIFT() - [func\_strings]

### Synopsis

Inserts one or more values to the beginning of a variable containing delimited text

### Since

1.8.0

### Description

Example: UNSHIFT example

```
exten => s,1,Set(UNSHIFT(array)=one,two,three)
```

This would insert one, two, and three before the values stored in the variable "array".  

### Syntax

```
UNSHIFT(varname[,delimiter])
```

##### Arguments

- `varname`
- `delimiter`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
