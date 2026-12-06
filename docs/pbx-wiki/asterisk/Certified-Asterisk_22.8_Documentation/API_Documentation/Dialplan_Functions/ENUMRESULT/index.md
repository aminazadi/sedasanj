---
title: ENUMRESULT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/ENUMRESULT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ENUMRESULT()

### Synopsis

Retrieve results from a ENUMQUERY.

### Since

1.6.0

### Description

This function will retrieve results from a previous use of the ENUMQUERY function.

### Syntax

```
ENUMRESULT(id,resultnum)
```

##### Arguments

- `id` - The identifier returned by the ENUMQUERY function.
- `resultnum` - The number of the result that you want to retrieve.  
   Results start at '1'. If this argument is specified as 'getnum', then it will return the total number of results that are available or -1 on error.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
