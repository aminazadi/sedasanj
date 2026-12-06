---
title: MUTEAUDIO() - [res_mutestream]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Functions/MUTEAUDIO/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MUTEAUDIO() - [res\_mutestream]

### Synopsis

Muting audio streams in the channel

### Since

1.8.0

### Description

The MUTEAUDIO function can be used to mute inbound (to the PBX) or outbound audio in a call.

Example: Mute incoming audio

```
exten => s,1,Set(MUTEAUDIO(in)=on)
```

Example: Do not mute incoming audio

```
exten => s,1,Set(MUTEAUDIO(in)=off)
```

### Syntax

```
MUTEAUDIO(direction)
```

##### Arguments

- `direction` - Must be one of

  - `in` - Inbound stream (to the PBX)
  - `out` - Outbound stream (from the PBX)
  - `all` - Both streams

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
