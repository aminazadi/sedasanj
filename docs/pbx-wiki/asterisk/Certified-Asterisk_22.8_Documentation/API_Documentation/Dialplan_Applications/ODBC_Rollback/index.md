---
title: ODBC_Rollback()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ODBC_Rollback/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_Rollback()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
