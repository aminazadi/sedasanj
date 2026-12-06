---
title: SayUnixTime() - [app_sayunixtime]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/SayUnixTime/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SayUnixTime() - [app\_sayunixtime]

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

- [Dialplan Functions STRFTIME](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/STRFTIME)
- [Dialplan Functions STRPTIME](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/STRPTIME)
- [Dialplan Functions IFTIME](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/IFTIME)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
