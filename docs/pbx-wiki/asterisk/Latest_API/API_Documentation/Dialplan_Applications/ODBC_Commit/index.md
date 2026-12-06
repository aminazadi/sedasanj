---
title: ODBC_Commit() - [res_odbc_transaction]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Applications/ODBC_Commit/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_Commit() - [res\_odbc\_transaction]

### Synopsis

Commits a currently open database transaction.

### Since

13.8.0

### Description

Commits the database transaction specified by *transaction ID* or the current active transaction, if not specified.

### Syntax

```
ODBC_Commit([transaction ID])
```

##### Arguments

- `transaction ID`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
