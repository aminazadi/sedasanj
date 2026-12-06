---
title: ODBC_Rollback()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ODBC_Rollback/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_Rollback()

### Synopsis

Rollback a currently open database transaction.

### Description

Rolls back the database transaction specified by *transaction ID* or the current active transaction, if not specified.

### Syntax

```
ODBC_Rollback([transaction ID])
```

##### Arguments

- `transaction ID`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
