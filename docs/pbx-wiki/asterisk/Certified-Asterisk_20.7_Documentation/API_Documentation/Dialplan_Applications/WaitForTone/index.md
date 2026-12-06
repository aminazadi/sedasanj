---
title: WaitForTone()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/WaitForTone/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitForTone()

### Synopsis

Wait for tone

### Since

16.21.0, 18.7.0, 19.0.0

### Description

Waits for a single-frequency tone to be detected before dialplan execution continues.

- `WAITFORTONESTATUS` - This indicates the result of the wait.

  - `SUCCESS`
  - `ERROR`
  - `TIMEOUT`
  - `HANGUP`

### Syntax

```
WaitForTone(freq,[duration_ms,[timeout,[times,[options]]]])
```

##### Arguments

- `freq` - Frequency of the tone to wait for.
- `duration_ms` - Minimum duration of tone, in ms. Default is 500ms. Using a minimum duration under 50ms is unlikely to produce accurate results.
- `timeout` - Maximum amount of time, in seconds, to wait for specified tone. Default is forever.
- `times` - Number of times the tone should be detected (subject to the provided timeout) before returning. Default is 1.
- `options`

  - `d` - Custom decibel threshold to use. Default is 16.
  - `s` - Squelch tone.

### See Also

- [Dialplan Applications PlayTones](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/PlayTones)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
