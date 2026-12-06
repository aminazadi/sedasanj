---
title: SayOrdinal() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayOrdinal() - [builtin]

### Synopsis

Say Ordinal Number.

### Since

16.21.0, 18.7.0

### Description

This application will play the ordinal sounds that correspond to the given *digits* (e.g. 1st, 42nd). Currently only English is supported.

Optionally, a *gender* may be specified. This will use the language that is currently set for the channel. See the CHANNEL() function for more information on setting the language for the channel. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in the same way as 'BackGround'.

### Syntax

```
SayOrdinal(digits,[gender])
```

##### Arguments

- `digits`
- `gender`

### See Also

- [Dialplan Applications SayAlpha](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Applications SayDigits](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayPhonetic](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)
- [Dialplan Functions CHANNEL](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)
- [Dialplan Functions SAYFILES](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/SAYFILES)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
