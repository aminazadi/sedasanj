---
title: RECEIVE CHAR¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/receive_char/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RECEIVE CHAR

### Synopsis

Receives one character from channels supporting it.

### Since

0.4.0

### Description

Receives a character of text on a channel. Most channels do not support the reception of text. Returns the decimal value of the character if one is received, or '0' if the channel does not support text reception. Returns '-1' only on error/hangup.

### Syntax

```
RECEIVE CHAR TIMEOUT
```

##### Arguments

- `timeout` - The maximum time to wait for input in milliseconds, or '0' for infinite. Most channels

### See Also

- [AGI Commands receive\_text](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/receive_text)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
