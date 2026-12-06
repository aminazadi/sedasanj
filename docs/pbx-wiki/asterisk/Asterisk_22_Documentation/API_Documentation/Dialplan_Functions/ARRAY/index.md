---
title: ARRAY() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/ARRAY/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ARRAY() - [func\_strings]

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

This documentation was generated from Asterisk branch 22 using version GIT
