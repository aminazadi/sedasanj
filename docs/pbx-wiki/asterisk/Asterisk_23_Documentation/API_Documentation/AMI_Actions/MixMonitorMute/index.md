---
title: MixMonitorMute - [app_mixmonitor]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/MixMonitorMute/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MixMonitorMute - [app\_mixmonitor]

### Synopsis

Mute / unMute a Mixmonitor recording.

### Since

1.8.0

### Description

This action may be used to mute a MixMonitor recording.

### Syntax

```
Action: MixMonitorMute
ActionID: <value>
Channel: <value>
Direction: <value>
State: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Used to specify the channel to mute.
- `Direction` - Which part of the recording to mute: read, write or both (from channel, to channel or both channels).
- `State` - Turn mute on or off : 1 to turn on, 0 to turn off.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
