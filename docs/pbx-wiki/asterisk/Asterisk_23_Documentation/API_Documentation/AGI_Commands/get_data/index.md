---
title: GET DATA¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AGI_Commands/get_data/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GET DATA

### Synopsis

Prompts for DTMF on a channel

### Since

0.4.0

### Description

Stream the given *file*, and receive DTMF data.

Returns the digits received from the channel at the other end.

### Syntax

```
GET DATA FILE TIMEOUT MAXDIGITS
```

##### Arguments

- `file`
- `timeout`
- `maxdigits`

### See Also

- [Dialplan Applications AGI](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
