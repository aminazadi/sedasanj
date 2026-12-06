---
title: UNSHIFT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/UNSHIFT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UNSHIFT()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
