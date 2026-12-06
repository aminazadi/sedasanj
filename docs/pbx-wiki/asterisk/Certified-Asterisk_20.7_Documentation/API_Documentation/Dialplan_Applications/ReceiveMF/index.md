---
title: ReceiveMF()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ReceiveMF/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ReceiveMF()

### Synopsis

Detects MF digits on a channel and saves them to a variable.

### Since

16.21.0, 18.7.0, 19.0.0

### Description

Reads a ST, STP, ST2P, or ST3P-terminated string of MF digits from the user in to the given *variable*.

This application does not automatically answer the channel and should be preceded with 'Answer' or 'Progress' as needed.

- `RECEIVEMFSTATUS` - This is the status of the read operation.

  - `START`
  - `ERROR`
  - `HANGUP`
  - `MAXDIGITS`
  - `TIMEOUT`

### Syntax

```
ReceiveMF(variable,[timeout,[options]])
```

##### Arguments

- `variable` - The input digits will be stored in the given *variable* name.
- `timeout` - The number of seconds to wait for all digits, if greater than '0'. Can be floating point. Default is no timeout.
- `options`

  - `d` - Delay audio by a frame to try to extra quelch.
  - `l` - Receive digits even if a key pulse (KP) has not yet been received. By default, this application will ignore all other digits until a KP has been received.
  - `k` - Do not return a character for the KP digit.
  - `m` - Mute conference.
  - `n` - Maximum number of digits, regardless of the sequence.
  - `o` - Enable override. Repeated KPs will clear all previous digits.
  - `q` - Quelch MF from in-band.
  - `r` - "Radio" mode (relaxed MF).
  - `s` - Do not return a character for ST digits.

### See Also

- [Dialplan Applications Read](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Read)
- [Dialplan Applications SendMF](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/SendMF)
- [Dialplan Applications ReceiveSF](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ReceiveSF)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
