---
title: ToneScan()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ToneScan/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ToneScan()

### Synopsis

Wait for period of time while scanning for call progress tones

### Since

16.23.0, 18.9.0, 19.1.0

### Description

Waits for a a distinguishable call progress tone and then exits. Unlike a conventional scanner, this is not currently capable of scanning for modem carriers.

- `TONESCANSTATUS`

  - `RINGING` - Audible ringback tone
  - `BUSY` - Busy tone
  - `SIT` - Special Information Tones
  - `VOICE` - Human voice detected
  - `DTMF` - DTMF digit
  - `FAX` - Fax (answering)
  - `MODEM` - Modem (answering)
  - `DIALTONE` - Dial tone
  - `NUT` - UK Number Unobtainable tone
  - `TIMEOUT` - Timeout reached before any positive detection
  - `HANGUP` - Caller hung up before any positive detection

### Syntax

```
ToneScan([zone,[timeout,[threshold,[options]]]])
```

##### Arguments

- `zone` - Call progress zone. Default is the system default.
- `timeout` - Maximum amount of time, in seconds, to wait for call progress or signal tones. Default is forever.
- `threshold` - DSP threshold required for a match. A higher number will require a longer match and may reduce false positives, at the expense of false negatives. Default is 1.
- `options`

  - `f` - Enable fax machine detection. By default, this is disabled.
  - `v` - Enable voice detection. By default, this is disabled.

### See Also

- [Dialplan Applications WaitForTone](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/WaitForTone)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
