---
title: SayAlphaCase()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayAlphaCase/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayAlphaCase()

### Synopsis

Say Alpha.

### Since

13.8.0

### Description

This application will play the sounds that correspond to the letters of the given *string*. Optionally, a *casetype* may be specified. This will be used for case-insensitive or case-sensitive pronunciations. If the channel variable **SAY\_DTMF\_INTERRUPT** is set to 'true' (case insensitive), then this application will react to DTMF in the same way as 'BackGround'.

### Syntax

```
SayAlphaCase(casetype,string)
```

##### Arguments

- `casetype`

  - `a` - Case sensitive (all) pronunciation. (Ex: SayAlphaCase(a,aBc); - lowercase a uppercase b lowercase c).
  - `l` - Case sensitive (lower) pronunciation. (Ex: SayAlphaCase(l,aBc); - lowercase a b lowercase c).
  - `n` - Case insensitive pronunciation. Equivalent to SayAlpha. (Ex: SayAlphaCase(n,aBc) - a b c).
  - `u` - Case sensitive (upper) pronunciation. (Ex: SayAlphaCase(u,aBc); - a uppercase b c).
- `string`

### See Also

- [Dialplan Applications SayDigits](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Applications SayPhonetic](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)
- [Dialplan Applications SayAlpha](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Functions CHANNEL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
