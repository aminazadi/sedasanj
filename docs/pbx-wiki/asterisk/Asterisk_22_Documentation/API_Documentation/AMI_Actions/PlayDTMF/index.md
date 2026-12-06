---
title: PlayDTMF - [app_senddtmf]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/PlayDTMF/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PlayDTMF - [app\_senddtmf]

### Synopsis

Play DTMF signal on a specific channel.

### Since

1.4.0

### Description

Plays a dtmf digit on the specified channel.

### Syntax

```
Action: PlayDTMF
ActionID: <value>
Channel: <value>
Digit: <value>
[Duration: <value>]
[Receive: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel name to send digit to.
- `Digit` - The DTMF digit to play.
- `Duration` - The duration, in milliseconds, of the digit to be played.
- `Receive` - Emulate receiving DTMF on this channel instead of sending it out.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
