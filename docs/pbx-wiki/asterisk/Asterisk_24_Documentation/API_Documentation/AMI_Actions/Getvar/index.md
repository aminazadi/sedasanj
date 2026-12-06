---
title: Getvar - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/Getvar/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Getvar - [builtin]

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

- [AMI Actions Setvar](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/Setvar)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
