---
title: EXPORT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/EXPORT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EXPORT()

### Synopsis

Set variables or dialplan functions on any arbitrary channel that exists.

### Since

16.30.0, 18.16.0, 19.8.0, 20.1.0

### Description

Allows setting variables or functions on any existing channel if it exists.

### Syntax

```
EXPORT(channel,var)
```

##### Arguments

- `channel` - The complete channel name: 'SIP/12-abcd1234'.
- `var` - Variable name

### See Also

- [Dialplan Functions IMPORT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/IMPORT)
- [Dialplan Functions MASTER\_CHANNEL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/MASTER_CHANNEL)
- [Dialplan Functions SHARED](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SHARED)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
