---
title: SAY NUMBER¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_number/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SAY NUMBER

### Synopsis

Says a given number.

### Since

0.4.0

### Description

Say a given number, returning early if any of the given DTMF digits are received on the channel. Returns '0' if playback completes without a digit being pressed, or the ASCII numerical value of the digit if one was pressed or '-1' on error/hangup.

### Syntax

```
SAY NUMBER NUMBER ESCAPE_DIGITS GENDER
```

##### Arguments

- `number`
- `escape_digits`
- `gender`

### See Also

- [AGI Commands say\_alpha](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_alpha)
- [AGI Commands say\_digits](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_digits)
- [AGI Commands say\_phonetic](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_phonetic)
- [AGI Commands say\_date](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_date)
- [AGI Commands say\_time](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_time)
- [AGI Commands say\_datetime](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/say_datetime)
- [Dialplan Applications AGI](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
