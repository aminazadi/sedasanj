---
title: DEC()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/DEC/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DEC()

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

This documentation was generated from Asterisk branch 21 using version GIT
