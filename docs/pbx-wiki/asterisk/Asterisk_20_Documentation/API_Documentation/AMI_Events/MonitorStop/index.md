---
title: MonitorStop - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/MonitorStop/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# MonitorStop - [builtin]

### Synopsis

Raised when monitoring has stopped on a channel.

### Syntax

```
Event: MonitorStop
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

- [AMI Events MonitorStart](/Asterisk_20_Documentation/API_Documentation/AMI_Events/MonitorStart)
- [Dialplan Applications StopMonitor](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/StopMonitor)
- [AMI Actions StopMonitor](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/StopMonitor)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
