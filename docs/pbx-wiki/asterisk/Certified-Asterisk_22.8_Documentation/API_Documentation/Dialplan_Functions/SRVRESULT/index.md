---
title: SRVRESULT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SRVRESULT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SRVRESULT()

### Synopsis

Retrieve results from an SRVQUERY.

### Since

1.8.0

### Description

This function will retrieve results from a previous use of the SRVQUERY function.

### Syntax

```
SRVRESULT(id,resultnum[,field])
```

##### Arguments

- `id` - The identifier returned by the SRVQUERY function.
- `resultnum` - The number of the result that you want to retrieve.  
   Results start at '1'. If this argument is specified as 'getnum', then it will return the total number of results that are available.
- `field` - The field of the result to retrieve.  
   The fields that can be retrieved are:

  - `host`
  - `port`
  - `priority`
  - `weight`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
