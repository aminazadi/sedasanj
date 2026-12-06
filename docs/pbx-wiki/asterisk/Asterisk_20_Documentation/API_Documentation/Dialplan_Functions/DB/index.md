---
title: DB() - [func_db]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/DB/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DB() - [func\_db]

### Synopsis

Read from or write to the Asterisk database.

### Since

1.2.0

### Description

This function will read from or write a value to the Asterisk database. On a read, this function returns the corresponding value from the database, or blank if it does not exist. Reading a database value will also set the variable DB\_RESULT. If you wish to find out if an entry exists, use the DB\_EXISTS function.

### Syntax

```
DB(family/key)
```

##### Arguments

- `family`
- `key`

### See Also

- [Dialplan Applications DBdel](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/DBdel)
- [Dialplan Functions DB\_DELETE](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/DB_DELETE)
- [Dialplan Applications DBdeltree](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/DBdeltree)
- [Dialplan Functions DB\_EXISTS](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/DB_EXISTS)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
