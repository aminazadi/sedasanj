---
title: SayPhonetic() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayPhonetic() - [builtin]

### Synopsis

Say Phonetic.

### Since

13.8.0

### Description

This application will play the sounds from the phonetic alphabet that correspond to the letters in the given *string*. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in the same way as 'BackGround'.

### Syntax

```
SayPhonetic(string)
```

##### Arguments

- `string`

### See Also

- [Dialplan Applications SayAlpha](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Applications SayDigits](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Functions SAYFILES](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/SAYFILES)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
