---
title: DATABASE PUT¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_put/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DATABASE PUT

### Synopsis

Adds/updates database value

### Since

0.4.0

### Description

Adds or updates an entry in the Asterisk database for a given *family*, *key*, and *value*.

Returns '1' if successful, '0' otherwise.

### Syntax

```
DATABASE PUT FAMILY KEY VALUE
```

##### Arguments

- `family`
- `key`
- `value`

### See Also

- [AGI Commands database\_get](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_get)
- [AGI Commands database\_del](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_del)
- [AGI Commands database\_deltree](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/database_deltree)
- [Dialplan Applications AGI](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
