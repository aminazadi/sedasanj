---
title: HANGUPCAUSE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/HANGUPCAUSE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HANGUPCAUSE()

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

- [Dialplan Functions HANGUPCAUSE\_KEYS](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/HANGUPCAUSE_KEYS)
- [Dialplan Applications HangupCauseClear](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/HangupCauseClear)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
