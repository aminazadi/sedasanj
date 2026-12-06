---
title: ODBC_FETCH() - [func_odbc]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/ODBC_FETCH/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_FETCH() - [func\_odbc]

### Synopsis

Fetch a row from a multirow query.

### Since

1.6.0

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

This documentation was generated from Asterisk branch 24 using version GIT
