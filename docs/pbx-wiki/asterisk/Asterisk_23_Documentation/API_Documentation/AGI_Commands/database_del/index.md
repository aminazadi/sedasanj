---
title: DATABASE DEL¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_del/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DATABASE DEL

### Synopsis

Removes database key/value

### Since

0.4.0

### Description

Deletes an entry in the Asterisk database for a given *family* and *key*.

Returns '1' if successful, '0' otherwise.

### Syntax

```
DATABASE DEL FAMILY KEY
```

##### Arguments

- `family`
- `key`

### See Also

- [AGI Commands database\_get](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_get)
- [AGI Commands database\_put](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_deltree](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_deltree)
- [Dialplan Applications AGI](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
