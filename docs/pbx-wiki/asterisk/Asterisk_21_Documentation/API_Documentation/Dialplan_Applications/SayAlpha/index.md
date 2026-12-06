---
title: SayAlpha()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SayAlpha/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayAlpha()

### Synopsis

Say Alpha.

### Since

13.8.0

### Description

This application will play the sounds that correspond to the letters of the given *string*. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in thesame way as 'BackGround'.

### Syntax

```
SayAlpha(string)
```

##### Arguments

- `string`

### See Also

- [Dialplan Applications SayDigits](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Applications SayPhonetic](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)
- [Dialplan Functions CHANNEL](/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)
- [Dialplan Functions SAYFILES](/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/SAYFILES)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
