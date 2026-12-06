---
title: SQL_ESC_BACKSLASHES()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/SQL_ESC_BACKSLASHES/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SQL\_ESC\_BACKSLASHES()

### Synopsis

Escapes backslashes for use in SQL statements.

### Description

Used in SQL templates to escape data which may contain backslashes '\' which are otherwise used to escape data.

Example: Escape with backslashes example

```
SELECT foo FROM bar WHERE baz='${SQL_ESC(${SQL_ESC_BACKSLASHES(${ARG1})})}'
```

### Syntax

```
SQL_ESC_BACKSLASHES(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
