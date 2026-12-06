---
title: INC() - [func_math]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/INC/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# INC() - [func\_math]

### Synopsis

Increments the value of a variable, while returning the updated value to the dialplan

### Since

1.8.0

### Description

Increments the value of a variable, while returning the updated value to the dialplan

Example: INC(MyVAR) - Increments MyVar

Note: INC(${MyVAR}) - Is wrong, as INC expects the variable name, not its value

### Syntax

```
INC(variable)
```

##### Arguments

- `variable` - The variable name to be manipulated, without the braces.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
