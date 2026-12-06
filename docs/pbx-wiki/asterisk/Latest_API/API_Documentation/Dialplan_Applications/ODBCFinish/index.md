---
title: ODBCFinish() - [func_odbc]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Applications/ODBCFinish/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBCFinish() - [func\_odbc]

### Synopsis

Clear the resultset of a sucessful multirow query.

### Since

1.6.0

### Description

For queries which are marked as mode=multirow, this will clear any remaining rows of the specified resultset.

### Syntax

```
ODBCFinish(result-id)
```

##### Arguments

- `result-id`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
