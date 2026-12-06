---
title: ODBC_Commit()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/ODBC_Commit/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC\_Commit()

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

This documentation was generated from Asterisk branch 21 using version GIT
