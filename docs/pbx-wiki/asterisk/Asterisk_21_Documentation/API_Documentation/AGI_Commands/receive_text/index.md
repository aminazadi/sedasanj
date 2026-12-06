---
title: RECEIVE TEXT¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AGI_Commands/receive_text/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RECEIVE TEXT

### Synopsis

Receives text from channels supporting it.

### Since

1.2.0

### Description

Receives a string of text on a channel. Most channels do not support the reception of text. Returns '-1' for failure or '1' for success, and the string in parenthesis.

### Syntax

```
RECEIVE TEXT TIMEOUT
```

##### Arguments

- `timeout` - The timeout to be the maximum time to wait for input in milliseconds, or '0' for infinite.

### See Also

- [AGI Commands receive\_char](/Asterisk_21_Documentation/API_Documentation/AGI_Commands/receive_char)
- [AGI Commands send\_text](/Asterisk_21_Documentation/API_Documentation/AGI_Commands/send_text)
- [Dialplan Applications AGI](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
