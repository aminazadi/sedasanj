---
title: DumpChan()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/DumpChan/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DumpChan()

### Synopsis

Dump Info About The Calling Channel.

### Since

1.2.0

### Description

Displays information on channel and listing of all channel variables. If *level* is specified, output is only displayed when the verbose level is currently set to that number or greater.

### Syntax

```
DumpChan([level])
```

##### Arguments

- `level` - Minimum verbose level

### See Also

- [Dialplan Applications NoOp](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/NoOp)
- [Dialplan Applications Verbose](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Verbose)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
