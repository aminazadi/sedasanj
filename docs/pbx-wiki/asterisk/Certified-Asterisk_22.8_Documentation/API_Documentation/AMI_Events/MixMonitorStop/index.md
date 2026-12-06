---
title: MixMonitorStop¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MixMonitorStop/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MixMonitorStop

### Synopsis

Raised when monitoring has stopped on a channel.

### Since

16.17.0, 18.3.0

### Syntax

```
Event: MixMonitorStop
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

### Class

CALL

### See Also

- [AMI Events MixMonitorStart](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MixMonitorStart)
- [Dialplan Applications StopMixMonitor](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/StopMixMonitor)
- [AMI Actions StopMixMonitor](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/StopMixMonitor)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
