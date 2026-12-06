---
title: DB_KEYS()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DB_KEYS/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DB\_KEYS()

### Synopsis

Obtain a list of keys within the Asterisk database.

### Since

10.0.0

### Description

This function will return a comma-separated list of keys existing at the prefix specified within the Asterisk database. If no argument is provided, then a list of key families will be returned.

### Syntax

```
DB_KEYS(prefix)
```

##### Arguments

- `prefix`

### See Also

- [Dialplan Functions DB\_KEYCOUNT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DB_KEYCOUNT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
