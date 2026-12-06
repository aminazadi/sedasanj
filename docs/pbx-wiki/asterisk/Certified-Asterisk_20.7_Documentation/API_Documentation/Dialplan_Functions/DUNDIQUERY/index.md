---
title: DUNDIQUERY()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/DUNDIQUERY/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DUNDIQUERY()

### Synopsis

Initiate a DUNDi query.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
