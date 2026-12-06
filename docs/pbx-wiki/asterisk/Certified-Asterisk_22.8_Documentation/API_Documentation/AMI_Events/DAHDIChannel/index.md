---
title: DAHDIChannel¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/DAHDIChannel/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DAHDIChannel

### Synopsis

Raised when a DAHDI channel is created or an underlying technology is associated with a DAHDI channel.

### Since

12.0.0

### Syntax

```
Event: DAHDIChannel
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
DAHDIGroup: <value>
DAHDISpan: <value>
DAHDIChannel: <value>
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
- `DAHDIGroup` - The DAHDI logical group associated with this channel.
- `DAHDISpan` - The DAHDI span associated with this channel.
- `DAHDIChannel` - The DAHDI channel associated with this channel.

### Class

CALL

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
