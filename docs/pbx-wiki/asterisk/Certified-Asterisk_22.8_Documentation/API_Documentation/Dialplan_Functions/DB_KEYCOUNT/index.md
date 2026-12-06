---
title: DB_KEYCOUNT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DB_KEYCOUNT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DB\_KEYCOUNT()

### Synopsis

Obtain the number of keys at a prefix within the Asterisk database.

### Since

16.26.0, 18.12.0, 19.4.0

### Description

This function will return the number of keys that exist at the prefix specified within the Asterisk database. If no argument is provided, then the number of all key families will be returned.

### Syntax

```
DB_KEYCOUNT(prefix)
```

##### Arguments

- `prefix`

### See Also

- [Dialplan Functions DB\_KEYS](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DB_KEYS)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
