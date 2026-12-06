---
title: BridgeEnter - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeEnter/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeEnter - [builtin]

### Synopsis

Raised when a channel enters a bridge.

### Since

12.0.0

### Syntax

```
Event: BridgeEnter
BridgeUniqueid: <value>
BridgeType: <value>
BridgeTechnology: <value>
BridgeCreator: <value>
BridgeName: <value>
BridgeNumChannels: <value>
BridgeVideoSourceMode: <value>
[BridgeVideoSource: <value>]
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
SwapUniqueid: <value>
```

##### Arguments

- `BridgeUniqueid`
- `BridgeType` - The type of bridge
- `BridgeTechnology` - Technology in use by the bridge
- `BridgeCreator` - Entity that created the bridge if applicable
- `BridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `BridgeNumChannels` - Number of channels in the bridge
- `BridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `BridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.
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
- `SwapUniqueid` - The uniqueid of the channel being swapped out of the bridge

### Class

CALL

### See Also

- [AMI Events BridgeCreate](/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeCreate)
- [AMI Events BridgeDestroy](/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeDestroy)
- [AMI Events BridgeLeave](/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeLeave)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
