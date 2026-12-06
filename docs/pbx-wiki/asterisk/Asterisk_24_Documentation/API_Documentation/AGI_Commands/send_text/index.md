---
title: SEND TEXT¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AGI_Commands/send_text/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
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

- [AGI Commands receive\_text](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/receive_text)
- [Dialplan Applications AGI](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
