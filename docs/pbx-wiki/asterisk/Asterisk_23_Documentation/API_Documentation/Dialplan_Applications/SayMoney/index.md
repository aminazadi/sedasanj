---
title: SayMoney() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SayMoney/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayMoney() - [builtin]

### Synopsis

Say Money.

### Since

16.21.0, 18.7.0

### Description

This application will play the currency sounds for the given floating point number in the current language. Currently only English and US Dollars is supported. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in the same way as 'BackGround'.

### Syntax

```
SayMoney(dollars)
```

##### Arguments

- `dollars`

### See Also

- [Dialplan Applications SayAlpha](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Applications SayNumber](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Applications SayPhonetic](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)
- [Dialplan Functions CHANNEL](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)
- [Dialplan Functions SAYFILES](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/SAYFILES)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
