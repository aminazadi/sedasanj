---
title: ARRAY()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/ARRAY/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ARRAY()

### Synopsis

Allows setting multiple variables at once.

### Since

1.4.0

### Description

The comma-delimited list passed as a value to which the function is set will be interpreted as a set of values to which the comma-delimited list of variable names in the argument should be set.

Example: Set var1 to 1 and var2 to 2

```
same => n,Set(ARRAY(var1,var2)=1,2)
```

### Syntax

```
ARRAY(var1[,var2[,...][,varN]])
```

##### Arguments

- `var1`
- `var2`
- `varN`

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
