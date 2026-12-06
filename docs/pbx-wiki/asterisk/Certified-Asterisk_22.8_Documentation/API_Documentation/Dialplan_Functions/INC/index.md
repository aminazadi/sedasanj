---
title: INC()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/INC/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# INC()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
