---
title: MuteAudio - [res_mutestream]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/MuteAudio/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MuteAudio - [res\_mutestream]

### Synopsis

Mute an audio stream.

### Since

1.8.0

### Description

Mute an incoming or outgoing audio stream on a channel.

### Syntax

```
Action: MuteAudio
ActionID: <value>
Channel: <value>
Direction: <value>
State: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The channel you want to mute.
- `Direction`

  - `in` - Set muting on inbound audio stream. (to the PBX)
  - `out` - Set muting on outbound audio stream. (from the PBX)
  - `all` - Set muting on inbound and outbound audio streams.
- `State`

  - `on` - Turn muting on.
  - `off` - Turn muting off.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
