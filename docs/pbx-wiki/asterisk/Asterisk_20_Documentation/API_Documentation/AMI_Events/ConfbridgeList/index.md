---
title: ConfbridgeList - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/ConfbridgeList/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfbridgeList - [app\_confbridge]

### Synopsis

Raised as part of the ConfbridgeList action response list.

### Since

13.20.0, 15.3.0

### Syntax

```
Event: ConfbridgeList
Conference: <value>
Admin: <value>
MarkedUser: <value>
WaitMarked: <value>
EndMarked: <value>
Waiting: <value>
Muted: <value>
Talking: <value>
AnsweredTime: <value>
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

- `Conference` - The name of the Confbridge conference.
- `Admin` - Identifies this user as an admin user.

  - `Yes`
  - `No`
- `MarkedUser` - Identifies this user as a marked user.

  - `Yes`
  - `No`
- `WaitMarked` - Must this user wait for a marked user to join?

  - `Yes`
  - `No`
- `EndMarked` - Does this user get kicked after the last marked user leaves?

  - `Yes`
  - `No`
- `Waiting` - Is this user waiting for a marked user to join?

  - `Yes`
  - `No`
- `Muted` - The current mute status.

  - `Yes`
  - `No`
- `Talking` - Is this user talking?

  - `Yes`
  - `No`
- `AnsweredTime` - The number of seconds the channel has been up.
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

REPORTING

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
