---
title: GET FULL VARIABLE¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AGI_Commands/get_full_variable/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# GET FULL VARIABLE

### Synopsis

Evaluates a channel expression

### Since

1.2.0

### Description

Evaluates the given *expression* against the channel specified by *channelname*, or the current channel if *channelname* is not provided.

Unlike GET VARIABLE, the *expression* is processed in a manner similar to dialplan evaluation, allowing complex and built-in variables to be accessed, e.g. 'The time is ${EPOCH}'

Returns '0' if no channel matching *channelname* exists, '1' otherwise.

Example return code: 200 result=1 (The time is 1578493800)

### Syntax

```
GET FULL VARIABLE EXPRESSION CHANNELNAME
```

##### Arguments

- `expression`
- `channelname`

### See Also

- [AGI Commands get\_variable](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/get_variable)
- [AGI Commands set\_variable](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/set_variable)
- [Dialplan Applications AGI](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
