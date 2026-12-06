---
title: PlayMF - [app_mf]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PlayMF/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# PlayMF - [app\_mf]

### Synopsis

Play MF digit on a specific channel.

### Since

16.21.0, 18.7.0, 19.0.0

### Description

Plays an MF digit on the specified channel.

### Syntax

```
Action: PlayMF
ActionID: <value>
Channel: <value>
Digit: <value>
[Duration: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel name to send digit to.
- `Digit` - The MF digit to play.
- `Duration` - The duration, in milliseconds, of the digit to be played.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
