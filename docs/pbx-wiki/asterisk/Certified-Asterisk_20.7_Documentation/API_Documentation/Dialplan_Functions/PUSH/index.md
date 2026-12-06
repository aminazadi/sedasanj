---
title: PUSH()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PUSH/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PUSH()

### Synopsis

Appends one or more values to the end of a variable containing delimited text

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
