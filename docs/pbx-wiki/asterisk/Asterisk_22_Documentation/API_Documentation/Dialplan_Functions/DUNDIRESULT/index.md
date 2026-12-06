---
title: DUNDIRESULT() - [pbx_dundi]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/DUNDIRESULT/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DUNDIRESULT() - [pbx\_dundi]

### Synopsis

Retrieve results from a DUNDIQUERY.

### Since

1.8.0

### Description

This function will retrieve results from a previous use\n" of the 'DUNDIQUERY' function.

### Syntax

```
DUNDIRESULT(id,resultnum)
```

##### Arguments

- `id` - The identifier returned by the 'DUNDIQUERY' function.
- `resultnum`

  - `number` - The number of the result that you want to retrieve, this starts at '1'
  - `getnum` - The total number of results that are available.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
