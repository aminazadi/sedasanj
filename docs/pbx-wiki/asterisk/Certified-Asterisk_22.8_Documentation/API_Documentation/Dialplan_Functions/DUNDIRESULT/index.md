---
title: DUNDIRESULT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DUNDIRESULT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DUNDIRESULT()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
