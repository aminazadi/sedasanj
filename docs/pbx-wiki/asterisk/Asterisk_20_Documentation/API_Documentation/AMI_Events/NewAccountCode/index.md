---
title: NewAccountCode - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/NewAccountCode/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# NewAccountCode - [builtin]

### Synopsis

Raised when a Channel's AccountCode is changed.

### Since

12.0.0

### Syntax

```
Event: NewAccountCode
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
OldAccountCode: <value>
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
- `OldAccountCode` - The channel's previous account code

### Class

CALL

### See Also

- [Dialplan Functions CHANNEL](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/CHANNEL)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
