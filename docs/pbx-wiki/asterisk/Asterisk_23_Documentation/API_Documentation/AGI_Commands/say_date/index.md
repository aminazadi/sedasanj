---
title: SAY DATE¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_date/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SAY DATE

### Synopsis

Says a given date.

### Since

1.2.0

### Description

Say a given date, returning early if any of the given DTMF digits are received on the channel. Returns '0' if playback completes without a digit being pressed, or the ASCII numerical value of the digit if one was pressed or '-1' on error/hangup.

### Syntax

```
SAY DATE DATE ESCAPE_DIGITS
```

##### Arguments

- `date` - Is number of seconds elapsed since 00:00:00 on January 1, 1970. Coordinated Universal Time (UTC).
- `escape_digits`

### See Also

- [AGI Commands say\_alpha](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_alpha)
- [AGI Commands say\_digits](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_digits)
- [AGI Commands say\_number](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_number)
- [AGI Commands say\_phonetic](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_phonetic)
- [AGI Commands say\_time](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_time)
- [AGI Commands say\_datetime](/Asterisk_23_Documentation/API_Documentation/AGI_Commands/say_datetime)
- [Dialplan Applications AGI](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
