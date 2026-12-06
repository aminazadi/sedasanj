---
title: SendDTMF() - [app_senddtmf]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/SendDTMF/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SendDTMF() - [app\_senddtmf]

### Synopsis

Sends arbitrary DTMF digits

### Since

0.3.0

### Description

It will send all digits or terminate if it encounters an error.

### Syntax

```
SendDTMF(digits,[timeout_ms,[duration_ms,[channel,[options]]]])
```

##### Arguments

- `digits` - List of digits 0-9,\*#,a-d,A-D to send also w for a half second pause, W for a one second pause, and f or F for a flash-hook if the channel supports flash-hook.
- `timeout_ms` - Amount of time to wait in ms between tones. (defaults to .25s)
- `duration_ms` - Duration of each digit
- `channel` - Channel where digits will be played
- `options`

  - `a` - Answer the channel specified by the 'channel' parameter if it is not already up. If no 'channel' parameter is provided, the current channel will be answered.

### See Also

- [Dialplan Applications Read](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Read)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
