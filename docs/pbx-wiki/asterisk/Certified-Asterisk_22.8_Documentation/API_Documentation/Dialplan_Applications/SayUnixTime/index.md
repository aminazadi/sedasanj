---
title: SayUnixTime()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayUnixTime/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayUnixTime()

### Synopsis

Says a specified time in a custom format.

### Since

0.7.0

### Description

Uses some of the sound files stored in */var/lib/asterisk/sounds* to construct a phrase saying the specified date and/or time in the specified format.

### Syntax

```
SayUnixTime([unixtime,[timezone,[format,[options]]]])
```

##### Arguments

- `unixtime` - time, in seconds since Jan 1, 1970. May be negative. Defaults to now.
- `timezone` - timezone, see */usr/share/zoneinfo* for a list. Defaults to machine default.
- `format` - a format the time is to be said in. See *voicemail.conf*. Defaults to 'ABdY "digits/at" IMp'
- `options`

  - `j` - Allow the calling user to dial digits to jump to that extension. This option is automatically enabled if **SAY\_DTMF\_INTERRUPT** is present on the channel and set to 'true' (case insensitive)

### See Also

- [Dialplan Functions STRFTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/STRFTIME)
- [Dialplan Functions STRPTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/STRPTIME)
- [Dialplan Functions IFTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/IFTIME)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
