---
title: Getvar¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Getvar/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Getvar

### Synopsis

Gets a channel variable or function value.

### Since

1.0.0

### Description

Get the value of a channel variable or function return.

Note

If a channel name is not provided then the variable is considered global.

### Syntax

```
Action: Getvar
ActionID: <value>
Channel: <value>
Variable: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel to read variable from.
- `Variable` - Variable name, function or expression.

### See Also

- [AMI Actions Setvar](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Setvar)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
