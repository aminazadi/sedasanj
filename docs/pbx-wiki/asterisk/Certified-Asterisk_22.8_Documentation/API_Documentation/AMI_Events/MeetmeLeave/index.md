---
title: MeetmeLeave¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MeetmeLeave/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetmeLeave

### Synopsis

Raised when a user leaves a MeetMe conference.

### Since

12.0.0

### Syntax

```
Event: MeetmeLeave
Meetme: <value>
User: <value>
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

- `Meetme` - The identifier for the MeetMe conference.
- `User` - The identifier of the MeetMe user who joined.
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
- `Duration` - The length of time in seconds that the Meetme user was in the conference.

### Class

CALL

### See Also

- [AMI Events MeetmeJoin](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MeetmeJoin)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
