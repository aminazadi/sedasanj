---
title: DATABASE DELTREE¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_deltree/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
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

- [AGI Commands database\_get](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_get)
- [AGI Commands database\_put](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_put)
- [AGI Commands database\_del](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/database_del)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
