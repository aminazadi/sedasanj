---
title: POP()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/POP/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# POP()

### Synopsis

Removes and returns the last item off of a variable containing delimited text

### Since

1.8.0

### Description

Example: POP example

```
exten => s,1,Set(array=one,two,three)
exten => s,n,While($["${SET(var=${POP(array)})}" != ""])
exten => s,n,NoOp(var is ${var})
exten => s,n,EndWhile
```

This would iterate over each value in array, right to left, and would result in NoOp(var is three), NoOp(var is two), and NoOp(var is one) being executed.  

### Syntax

```
POP(varname[,delimiter])
```

##### Arguments

- `varname`
- `delimiter`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
