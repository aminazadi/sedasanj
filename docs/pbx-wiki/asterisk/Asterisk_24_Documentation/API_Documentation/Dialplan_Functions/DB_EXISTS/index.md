---
title: DB_EXISTS() - [func_db]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/DB_EXISTS/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DB\_EXISTS() - [func\_db]

### Synopsis

Check to see if a key exists in the Asterisk database.

### Since

1.2.0

### Description

This function will check to see if a key exists in the Asterisk database. If it exists, the function will return '1'. If not, it will return '0'. Checking for existence of a database key will also set the variable DB\_RESULT to the key's value if it exists.

### Syntax

```
DB_EXISTS(family/key)
```

##### Arguments

- `family`
- `key`

### See Also

- [Dialplan Functions DB](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/DB)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
