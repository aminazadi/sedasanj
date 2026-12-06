---
title: MixMonitorMute¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MixMonitorMute/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MixMonitorMute

### Synopsis

Raised when monitoring is muted or unmuted on a channel.

### Since

16.17.0, 18.3.0

### Syntax

```
Event: MixMonitorMute
Channel: <value>
ChannelState: <value>
ChannelStateDesc: <value>
CallerIDNum: <value>
CallerIDName: <value>
ConnectedLineNum: <value>
ConnectedLineName: <value>
Language: <value>
AccountCode: <value>
Context: <value>
Exten: <value>
Priority: <value>
Uniqueid: <value>
Linkedid: <value>
Direction: <value>
State: <value>
```

##### Arguments

- `Channel`
- `ChannelState` - A numeric code for the channel's current state, related to ChannelStateDesc
- `ChannelStateDesc`

  - `Down`
  - `Rsrvd`
  - `OffHook`
  - `Dialing`
  - `Ring`
  - `Ringing`
  - `Up`
  - `Busy`
  - `Dialing Offhook`
  - `Pre-ring`
  - `Unknown`
- `CallerIDNum`
- `CallerIDName`
- `ConnectedLineNum`
- `ConnectedLineName`
- `Language`
- `AccountCode`
- `Context`
- `Exten`
- `Priority`
- `Uniqueid`
- `Linkedid` - Uniqueid of the oldest channel associated with this channel.
- `Direction` - Which part of the recording was muted or unmuted: read, write or both (from channel, to channel or both directions).
- `State` - If the monitoring was muted or unmuted: 1 when muted, 0 when unmuted.

### Class

CALL

### See Also

- [AMI Actions MixMonitorMute](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/MixMonitorMute)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
