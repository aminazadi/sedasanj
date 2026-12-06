---
title: DATABASE GET¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_get/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

- [AGI Commands database\_put](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_del](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_del)
- [AGI Commands database\_deltree](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_deltree)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
