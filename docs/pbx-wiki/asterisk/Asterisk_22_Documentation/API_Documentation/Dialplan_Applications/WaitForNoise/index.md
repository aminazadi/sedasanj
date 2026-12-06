---
title: WaitForNoise() - [app_waitforsilence]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/WaitForNoise/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# WaitForNoise() - [app\_waitforsilence]

### Synopsis

Waits for a specified amount of noise.

### Since

1.6.1.0

### Description

Waits for up to *noiserequired* milliseconds of noise, *iterations* times. An optional *timeout* specified the number of seconds to return after, even if we do not receive the specified amount of noise. Use *timeout* with caution, as it may defeat the purpose of this application, which is to wait indefinitely until noise is detected on the line.

### Syntax

```
WaitForNoise([noiserequired,[iterations,[timeout]]])
```

##### Arguments

- `noiserequired` - If not specified, defaults to '1000' milliseconds.
- `iterations` - If not specified, defaults to '1'.
- `timeout` - Is specified only to avoid an infinite loop in cases where silence is never achieved.

### See Also

- [Dialplan Applications WaitForSilence](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/WaitForSilence)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
