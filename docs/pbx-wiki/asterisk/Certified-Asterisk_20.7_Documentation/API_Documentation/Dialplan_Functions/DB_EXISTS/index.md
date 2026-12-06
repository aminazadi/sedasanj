---
title: DB_EXISTS()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/DB_EXISTS/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DB\_EXISTS()

### Synopsis

Check to see if a key exists in the Asterisk database.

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

- [Dialplan Functions DB](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/DB)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
