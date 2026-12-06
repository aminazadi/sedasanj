---
title: DATABASE DEL¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_del/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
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

- [AGI Commands database\_get](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_get)
- [AGI Commands database\_put](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_deltree](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_deltree)
- [Dialplan Applications AGI](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
