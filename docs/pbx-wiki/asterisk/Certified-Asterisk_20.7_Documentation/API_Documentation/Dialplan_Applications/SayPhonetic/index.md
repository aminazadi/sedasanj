---
title: SayPhonetic()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayPhonetic()

### Synopsis

Say Phonetic.

### Description

This application will play the sounds from the phonetic alphabet that correspond to the letters in the given *string*. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in the same way as 'BackGround'.

### Syntax

```
SayPhonetic(string)
```

##### Arguments

- `string`

### See Also

- [Dialplan Applications SayAlpha](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Applications SayDigits](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Functions SAYFILES](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/SAYFILES)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
