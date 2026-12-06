---
title: DATABASE DEL¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AGI_Commands/database_del/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DATABASE DEL

### Synopsis

Removes database key/value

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

- [AGI Commands database\_get](/Certified-Asterisk_20.7_Documentation/API_Documentation/AGI_Commands/database_get)
- [AGI Commands database\_put](/Certified-Asterisk_20.7_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_deltree](/Certified-Asterisk_20.7_Documentation/API_Documentation/AGI_Commands/database_deltree)
- [Dialplan Applications AGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
