---
title: ODBC() - [res_odbc_transaction]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/ODBC/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ODBC() - [res\_odbc\_transaction]

### Synopsis

Controls ODBC transaction properties.

### Since

13.8.0

### Description

The ODBC() function allows setting several properties to influence how a connected database processes transactions.

### Syntax

```
ODBC(property[,argument])
```

##### Arguments

- `property`

  - `transaction` - Gets or sets the active transaction ID. If set, and the transaction ID does not exist and a *database name* is specified as an argument, it will be created.
  - `forcecommit` - Controls whether a transaction will be automatically committed when the channel hangs up. Defaults to forcecommit value from the relevant DSN (which defaults to false). If a *transaction ID* is specified in the optional argument, the property will be applied to that ID, otherwise to the current active ID.
  - `isolation` - Controls the data isolation on uncommitted transactions. May be one of the following: 'read\_committed', 'read\_uncommitted', 'repeatable\_read', or 'serializable'. Defaults to the database setting in *res\_odbc.conf* or 'read\_committed' if not specified. If a *transaction ID* is specified as an optional argument, it will be applied to that ID, otherwise the current active ID.
- `argument`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
