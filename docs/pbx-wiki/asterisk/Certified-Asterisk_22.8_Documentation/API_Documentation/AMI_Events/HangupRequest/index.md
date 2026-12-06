---
title: HangupRequest¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/HangupRequest/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HangupRequest

### Synopsis

Raised when a hangup is requested.

### Since

12.0.0

### Syntax

```
Event: HangupRequest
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
Cause: <value>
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
- `Cause` - A numeric cause code for why the channel was hung up.

### Class

CALL

### See Also

- [AMI Events SoftHangupRequest](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/SoftHangupRequest)
- [AMI Events Hangup](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/Hangup)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
