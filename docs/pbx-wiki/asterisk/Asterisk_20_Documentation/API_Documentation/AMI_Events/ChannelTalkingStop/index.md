---
title: ChannelTalkingStop - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/ChannelTalkingStop/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ChannelTalkingStop - [builtin]

### Synopsis

Raised when talking is no longer detected on a channel.

### Since

12.4.0

### Syntax

```
Event: ChannelTalkingStop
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
Duration: <value>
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
- `Duration` - The length in time, in milliseconds, that talking was detected on the channel.

### Class

CLASS

### See Also

- [Dialplan Functions TALK\_DETECT](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/TALK_DETECT)
- [AMI Events ChannelTalkingStart](/Asterisk_20_Documentation/API_Documentation/AMI_Events/ChannelTalkingStart)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
