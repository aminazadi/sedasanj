---
title: SessionTimeout - [chan_sip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/SessionTimeout/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SessionTimeout - [chan\_sip]

### Synopsis

Raised when a SIP session times out.

### Syntax

```
Event: SessionTimeout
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
Source: <value>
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
- `Source` - The source of the session timeout.

  - `RTPTimeout`
  - `SIPSessionTimer`

### Class

CALL

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
