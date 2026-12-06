---
title: SendSF()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SendSF/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SendSF()

### Synopsis

Sends arbitrary SF digits on the current or specified channel.

### Since

16.24.0, 18.10.0, 19.2.0

### Description

It will send all digits or terminate if it encounters an error.

### Syntax

```
SendSF(digits,[frequency,[channel]])
```

##### Arguments

- `digits` - List of digits 0-9 to send; w for a half-second pause, also f or F for a flash-hook if the channel supports flash-hook, h or H for 250 ms of 2600 Hz, and W for a wink if the channel supports wink.
- `frequency` - Frequency to use. (defaults to 2600 Hz).
- `channel` - Channel where digits will be played

### See Also

- [Dialplan Applications SendDTMF](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SendDTMF)
- [Dialplan Applications SendMF](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SendMF)
- [Dialplan Applications ReceiveMF](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ReceiveMF)
- [Dialplan Applications ReceiveSF](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ReceiveSF)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
