---
title: DEC() - [func_math]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/DEC/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DEC() - [func\_math]

### Synopsis

Decrements the value of a variable, while returning the updated value to the dialplan

### Since

1.8.0

### Description

Decrements the value of a variable, while returning the updated value to the dialplan

Example: Decrements MyVAR

```
same => n,NoOp(${DEC(MyVAR)})
```

Note

DEC(${MyVAR}) is wrong, as DEC expects the variable name, not its value

### Syntax

```
DEC(variable)
```

##### Arguments

- `variable` - The variable name to be manipulated, without the braces.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
