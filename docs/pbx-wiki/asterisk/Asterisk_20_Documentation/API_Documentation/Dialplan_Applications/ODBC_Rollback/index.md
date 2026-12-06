---
title: ODBC_Rollback() - [res_odbc_transaction]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ODBC_Rollback/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_Rollback() - [res\_odbc\_transaction]

### Synopsis

Rollback a currently open database transaction.

### Since

13.8.0

### Description

Rolls back the database transaction specified by *transaction ID* or the current active transaction, if not specified.

### Syntax

```
ODBC_Rollback([transaction ID])
```

##### Arguments

- `transaction ID`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
