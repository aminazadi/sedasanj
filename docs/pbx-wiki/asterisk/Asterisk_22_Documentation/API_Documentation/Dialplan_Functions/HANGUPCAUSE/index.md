---
title: HANGUPCAUSE() - [func_hangupcause]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/HANGUPCAUSE/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HANGUPCAUSE() - [func\_hangupcause]

### Synopsis

Gets per-channel hangupcause information from the channel.

### Since

11.0.0

### Description

Gets technology-specific or translated Asterisk cause code information from the channel for the specified channel that resulted from a dial.

### Syntax

```
HANGUPCAUSE(channel,type)
```

##### Arguments

- `channel` - The name of the channel for which to retrieve cause information.
- `type` - Parameter describing which type of information is requested. Types are:

  - `tech` - Technology-specific cause information
  - `ast` - Translated Asterisk cause code

### See Also

- [Dialplan Functions HANGUPCAUSE\_KEYS](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/HANGUPCAUSE_KEYS)
- [Dialplan Applications HangupCauseClear](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/HangupCauseClear)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
