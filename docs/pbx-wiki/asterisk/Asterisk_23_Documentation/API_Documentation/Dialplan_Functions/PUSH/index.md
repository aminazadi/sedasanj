---
title: PUSH() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/PUSH/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PUSH() - [func\_strings]

### Synopsis

Appends one or more values to the end of a variable containing delimited text

### Since

1.8.0

### Description

Example: PUSH example

```
exten => s,1,Set(PUSH(array)=one,two,three)
```

This would append one, two, and three to the end of the values stored in the variable "array".  

### Syntax

```
PUSH(varname[,delimiter])
```

##### Arguments

- `varname`
- `delimiter`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
