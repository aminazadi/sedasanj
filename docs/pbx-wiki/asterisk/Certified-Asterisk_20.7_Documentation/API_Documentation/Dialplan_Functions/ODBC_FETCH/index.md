---
title: ODBC_FETCH()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/ODBC_FETCH/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_FETCH()

### Synopsis

Fetch a row from a multirow query.

### Description

For queries which are marked as mode=multirow, the original query returns a *result-id* from which results may be fetched. This function implements the actual fetch of the results.

This also sets **ODBC\_FETCH\_STATUS**.

- `ODBC_FETCH_STATUS`

  - `SUCESS` - If rows are available.
  - `FAILURE` - If no rows are available.

### Syntax

```
ODBC_FETCH(result-id)
```

##### Arguments

- `result-id`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
