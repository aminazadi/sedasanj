---
title: Morsecode()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Morsecode/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Morsecode()

### Synopsis

Plays morse code.

### Since

1.4.0

### Description

Plays the Morse code equivalent of the passed string.

This application does not automatically answer and should be preceded by an application such as Answer() or Progress().

This application uses the following variables:

- `MORSEDITLEN` - Use this value in (ms) for length of dit
- `MORSETONE` - The pitch of the tone in (Hz), default is 800
- `MORSESPACETONE` - The pitch of the spaces in (Hz), default is 0
- `MORSETYPE` - The code type to use (AMERICAN for standard American Morse or INTERNATIONAL for international code. Default is INTERNATIONAL).

### Syntax

```
Morsecode(string)
```

##### Arguments

- `string` - String to playback as morse code to channel

### See Also

- [Dialplan Applications SayAlpha](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayAlpha)
- [Dialplan Applications SayPhonetic](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SayPhonetic)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
