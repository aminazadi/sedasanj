---
title: ReceiveSF()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/ReceiveSF/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ReceiveSF()

### Synopsis

Detects SF digits on a channel and saves them to a variable.

### Since

16.24.0, 18.10.0, 19.2.0

### Description

Reads SF digits from the user in to the given *variable*.

This application does not automatically answer the channel and should be preceded with 'Answer' or 'Progress' as needed.

- `RECEIVESFSTATUS` - This is the status of the read operation.

  - `START`
  - `ERROR`
  - `HANGUP`
  - `MAXDIGITS`
  - `TIMEOUT`

### Syntax

```
ReceiveSF(variable,[digits,[timeout,[frequency,[options]]]])
```

##### Arguments

- `variable` - The input digits will be stored in the given *variable* name.
- `digits` - Maximum number of digits to read. Default is unlimited.
- `timeout` - The number of seconds to wait for all digits, if greater than '0'. Can be floating point. Default is no timeout.
- `frequency` - The frequency for which to detect pulsed digits. Default is 2600 Hz.
- `options`

  - `d` - Delay audio by a frame to try to extra quelch.
  - `e` - Allow receiving extra pulses 11 through 16.
  - `m` - Mute conference.
  - `q` - Quelch SF from in-band.
  - `r` - "Radio" mode (relaxed SF).

### See Also

- [Dialplan Applications ReceiveMF](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/ReceiveMF)
- [Dialplan Applications SendMF](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SendMF)
- [Dialplan Applications SendSF](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/SendSF)
- [Dialplan Applications Read](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Read)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
