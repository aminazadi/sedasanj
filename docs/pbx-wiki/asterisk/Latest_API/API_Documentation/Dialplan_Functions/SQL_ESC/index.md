---
title: SQL_ESC() - [func_odbc]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/SQL_ESC/
system: asterisk
component: Latest_API
version: all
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

This documentation was generated from Asterisk branch 23 using version GIT
