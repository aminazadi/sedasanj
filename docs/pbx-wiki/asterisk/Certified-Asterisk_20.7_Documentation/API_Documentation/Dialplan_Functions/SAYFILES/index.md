---
title: SAYFILES()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/SAYFILES/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SAYFILES()

### Synopsis

Returns the ampersand-delimited file names that would be played by the Say applications (e.g. SayAlpha, SayDigits).

### Since

16.21.0, 18.7.0, 19.0.0

### Description

Returns the files that would be played by a Say application. These filenames could then be passed directly into Playback, BackGround, Read, Queue, or any application which supports playback of multiple ampersand-delimited files.

Example: Read using the number 123

```
same => n,Read(response,${SAYFILES(123,number)})
```

### Syntax

```
SAYFILES(value,type)
```

##### Arguments

- `value` - The value to be translated to filenames.
- `type` - Say application type.

  - `alpha` - Files played by SayAlpha(). Default if none is specified.
  - `digits` - Files played by SayDigits().
  - `money` - Files played by SayMoney(). Currently supported for English and US dollars only.
  - `number` - Files played by SayNumber(). Currently supported for English only.
  - `ordinal` - Files played by SayOrdinal(). Currently supported for English only.
  - `phonetic` - Files played by SayPhonetic().

### See Also

- [Dialplan Applications SayAlpha](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Applications SayDigits](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayDigits)
- [Dialplan Applications SayMoney](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayMoney)
- [Dialplan Applications SayNumber](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayNumber)
- [Dialplan Applications SayOrdinal](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayOrdinal)
- [Dialplan Applications SayPhonetic](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
