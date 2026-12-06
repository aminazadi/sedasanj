---
title: SAY DATETIME¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_datetime/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SAY DATETIME

### Synopsis

Says a given time as specified by the format given.

### Since

1.2.0

### Description

Say a given time, returning early if any of the given DTMF digits are received on the channel. Returns '0' if playback completes without a digit being pressed, or the ASCII numerical value of the digit if one was pressed or '-1' on error/hangup.

### Syntax

```
SAY DATETIME TIME ESCAPE_DIGITS FORMAT TIMEZONE
```

##### Arguments

- `time` - Is number of seconds elapsed since 00:00:00 on January 1, 1970, Coordinated Universal Time (UTC)
- `escape_digits`
- `format` - Is the format the time should be said in. See *voicemail.conf* (defaults to 'ABdY 'digits/at' IMp').
- `timezone` - Acceptable values can be found in */usr/share/zoneinfo* Defaults to machine default.

### See Also

- [AGI Commands say\_alpha](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_alpha)
- [AGI Commands say\_digits](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_digits)
- [AGI Commands say\_number](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_number)
- [AGI Commands say\_phonetic](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_phonetic)
- [AGI Commands say\_date](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_date)
- [AGI Commands say\_time](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_time)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
