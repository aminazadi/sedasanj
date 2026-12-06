---
title: SEND TEXT¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/send_text/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SEND TEXT

### Synopsis

Sends text to channels supporting it.

### Since

0.4.0

### Description

Sends the given text on a channel. Most channels do not support the transmission of text. Returns '0' if text is sent, or if the channel does not support text transmission. Returns '-1' only on error/hangup.

### Syntax

```
SEND TEXT TEXT TO SEND
```

##### Arguments

- `text to send` - Text consisting of greater than one word should be placed in quotes since the command only accepts a single argument.

### See Also

- [AGI Commands receive\_text](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/receive_text)
- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
