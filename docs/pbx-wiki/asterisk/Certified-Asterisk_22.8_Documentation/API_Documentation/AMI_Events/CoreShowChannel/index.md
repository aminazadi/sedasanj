---
title: CoreShowChannel¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/CoreShowChannel/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CoreShowChannel

### Synopsis

Raised in response to a CoreShowChannels command.

### Since

18.26.0, 20.11.0, 21.6.0, 22.1.0

### Syntax

```
Event: CoreShowChannel
ActionID: <value>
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
BridgeId: <value>
Application: <value>
ApplicationData: <value>
Duration: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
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
- `BridgeId` - Identifier of the bridge the channel is in, may be empty if not in one
- `Application` - Application currently executing on the channel
- `ApplicationData` - Data given to the currently executing application
- `Duration` - The amount of time the channel has existed

### Class

CALL

### See Also

- [AMI Actions CoreShowChannels](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/CoreShowChannels)
- [AMI Events CoreShowChannelsComplete](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/CoreShowChannelsComplete)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
