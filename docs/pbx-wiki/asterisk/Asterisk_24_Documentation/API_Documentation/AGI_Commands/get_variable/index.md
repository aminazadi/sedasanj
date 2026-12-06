---
title: GET VARIABLE¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AGI_Commands/get_variable/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GET VARIABLE

### Synopsis

Gets a channel variable.

### Since

0.4.0

### Description

Returns '0' if *variablename* is not set. Returns '1' if *variablename* is set and returns the variable in parentheses.

Example return code: 200 result=1 (testvariable)

### Syntax

```
GET VARIABLE VARIABLENAME
```

##### Arguments

- `variablename`

### See Also

- [AGI Commands get\_full\_variable](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/get_full_variable)
- [AGI Commands set\_variable](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/set_variable)
- [Dialplan Applications AGI](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
