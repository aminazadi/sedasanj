---
title: Setvar - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/Setvar/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Setvar - [builtin]

### Synopsis

Sets a channel variable or function value.

### Since

1.0.0

### Description

This command can be used to set the value of channel variables or dialplan functions.

Note

If a channel name is not provided then the variable is considered global.

### Syntax

```
Action: Setvar
ActionID: <value>
Channel: <value>
Variable: <value>
Value: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel to set variable for.
- `Variable` - Variable name, function or expression.
- `Value` - Variable or function value.

### See Also

- [AMI Actions Getvar](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/Getvar)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
