---
title: SAY PHONETIC¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_phonetic/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SAY PHONETIC

### Synopsis

Says a given character string with phonetics.

### Since

1.0.0

### Description

Say a given character string with phonetics, returning early if any of the given DTMF digits are received on the channel. Returns '0' if playback completes without a digit pressed, the ASCII numerical value of the digit if one was pressed, or '-1' on error/hangup.

### Syntax

```
SAY PHONETIC STRING ESCAPE_DIGITS
```

##### Arguments

- `string`
- `escape_digits`

### See Also

- [AGI Commands say\_alpha](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_alpha)
- [AGI Commands say\_digits](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_digits)
- [AGI Commands say\_number](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_number)
- [AGI Commands say\_date](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_date)
- [AGI Commands say\_time](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_time)
- [AGI Commands say\_datetime](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/say_datetime)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
