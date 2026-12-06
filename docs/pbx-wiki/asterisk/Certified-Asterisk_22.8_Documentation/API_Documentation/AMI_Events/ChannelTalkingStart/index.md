---
title: ChannelTalkingStart¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ChannelTalkingStart/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ChannelTalkingStart

### Synopsis

Raised when talking is detected on a channel.

### Since

12.4.0

### Syntax

```
Event: ChannelTalkingStart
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

CLASS

### See Also

- [Dialplan Functions TALK\_DETECT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TALK_DETECT)
- [AMI Events ChannelTalkingStop](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ChannelTalkingStop)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
