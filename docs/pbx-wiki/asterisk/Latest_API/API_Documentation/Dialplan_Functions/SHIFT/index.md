---
title: SHIFT() - [func_strings]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/SHIFT/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SHIFT() - [func\_strings]

### Synopsis

Removes and returns the first item off of a variable containing delimited text

### Since

1.8.0

### Description

Example: SHIFT example

```
exten => s,1,Set(array=one,two,three)
exten => s,n,While($["${SET(var=${SHIFT(array)})}" != ""])
exten => s,n,NoOp(var is ${var})
exten => s,n,EndWhile
```

This would iterate over each value in array, left to right, and would result in NoOp(var is one), NoOp(var is two), and NoOp(var is three) being executed.  

### Syntax

```
SHIFT(varname[,delimiter])
```

##### Arguments

- `varname`
- `delimiter`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
