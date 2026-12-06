---
title: SayAlpha()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayAlpha/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayAlpha()

### Synopsis

Say Alpha.

### Description

This application will play the sounds that correspond to the letters of the given *string*. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in thesame way as 'BackGround'.

### Syntax

```
SayAlpha(string)
```

##### Arguments

- `string`

### See Also

- [Dialplan Applications SayDigits](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Applications SayPhonetic](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)
- [Dialplan Functions CHANNEL](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)
- [Dialplan Functions SAYFILES](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/SAYFILES)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
