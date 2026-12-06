---
title: DATABASE GET¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AGI_Commands/database_get/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DATABASE GET

### Synopsis

Gets database value

### Since

0.4.0

### Description

Retrieves an entry in the Asterisk database for a given *family* and *key*.

Returns '0' if *key* is not set. Returns '1' if *key* is set and returns the variable in parenthesis.

Example return code: 200 result=1 (testvariable)

### Syntax

```
DATABASE GET FAMILY KEY
```

##### Arguments

- `family`
- `key`

### See Also

- [AGI Commands database\_put](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_del](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/database_del)
- [AGI Commands database\_deltree](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/database_deltree)
- [Dialplan Applications AGI](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
