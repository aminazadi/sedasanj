---
title: DTMFEnd¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/DTMFEnd/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DTMFEnd

### Synopsis

Raised when a DTMF digit has ended on a channel.

### Since

16.24.0, 18.10.0, 19.2.0

### Syntax

```
Event: DTMFEnd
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
Digit: <value>
DurationMs: <value>
Direction: <value>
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
- `Digit` - DTMF digit received or transmitted (0-9, A-E, # or \*
- `DurationMs` - Duration (in milliseconds) DTMF was sent/received
- `Direction`

  - `Received`
  - `Sent`

### Class

DTMF

### See Also

- [AMI Events DTMFBegin](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/DTMFBegin)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
