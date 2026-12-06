---
title: DUNDIQUERY() - [pbx_dundi]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/DUNDIQUERY/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DUNDIQUERY() - [pbx\_dundi]

### Synopsis

Initiate a DUNDi query.

### Since

1.8.0

### Description

This will do a DUNDi lookup of the given phone number.

The result of this function will be a numeric ID that can be used to retrieve the results with the 'DUNDIRESULT' function.

### Syntax

```
DUNDIQUERY(number,context,options)
```

##### Arguments

- `number`
- `context` - If not specified the default will be 'e164'.
- `options`

  - `b` - Bypass the internal DUNDi cache

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
