---
title: DATABASE DELTREE¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_deltree/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# DATABASE DELTREE

### Synopsis

Removes database keytree/value

### Since

0.4.0

### Description

Deletes a *family* or specific *keytree* within a *family* in the Asterisk database.

Returns '1' if successful, '0' otherwise.

### Syntax

```
DATABASE DELTREE FAMILY KEYTREE
```

##### Arguments

- `family`
- `keytree`

### See Also

- [AGI Commands database\_get](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_get)
- [AGI Commands database\_put](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_del](/Asterisk_20_Documentation/API_Documentation/AGI_Commands/database_del)
- [Dialplan Applications AGI](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
