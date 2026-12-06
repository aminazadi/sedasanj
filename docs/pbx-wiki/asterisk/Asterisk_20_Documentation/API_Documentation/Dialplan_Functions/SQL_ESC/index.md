---
title: SQL_ESC() - [func_odbc]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/SQL_ESC/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SQL\_ESC() - [func\_odbc]

### Synopsis

Escapes single ticks for use in SQL statements.

### Since

1.4.0

### Description

Used in SQL templates to escape data which may contain single ticks ''' which are otherwise used to delimit data.

Example: Escape example

```
SELECT foo FROM bar WHERE baz='${SQL_ESC(${ARG1})}'
```

### Syntax

```
SQL_ESC(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
