---
title: DB_DELETE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DB_DELETE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DB\_DELETE()

### Synopsis

Return a value from the database and delete it.

### Since

1.4.0

### Description

This function will retrieve a value from the Asterisk database and then remove that key from the database. **DB\_RESULT** will be set to the key's value if it exists.

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be read from the dialplan, and not directly from external protocols. It can, however, be executed as a write operation ('DB\_DELETE(family, key)=ignored')

### Syntax

```
DB_DELETE(family/key)
```

##### Arguments

- `family`
- `key`

### See Also

- [Dialplan Applications DBdel](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/DBdel)
- [Dialplan Functions DB](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/DB)
- [Dialplan Applications DBdeltree](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/DBdeltree)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
