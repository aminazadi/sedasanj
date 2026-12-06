---
title: ChanSpyStart - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/ChanSpyStart/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ChanSpyStart - [builtin]

### Synopsis

Raised when one channel begins spying on another channel.

### Since

12.0.0

### Syntax

```
Event: ChanSpyStart
SpyerChannel: <value>
SpyerChannelState: <value>
SpyerChannelStateDesc: <value>
SpyerCallerIDNum: <value>
SpyerCallerIDName: <value>
SpyerConnectedLineNum: <value>
SpyerConnectedLineName: <value>
SpyerLanguage: <value>
SpyerAccountCode: <value>
SpyerContext: <value>
SpyerExten: <value>
SpyerPriority: <value>
SpyerUniqueid: <value>
SpyerLinkedid: <value>
SpyeeChannel: <value>
SpyeeChannelState: <value>
SpyeeChannelStateDesc: <value>
SpyeeCallerIDNum: <value>
SpyeeCallerIDName: <value>
SpyeeConnectedLineNum: <value>
SpyeeConnectedLineName: <value>
SpyeeLanguage: <value>
SpyeeAccountCode: <value>
SpyeeContext: <value>
SpyeeExten: <value>
SpyeePriority: <value>
SpyeeUniqueid: <value>
SpyeeLinkedid: <value>
```

##### Arguments

- `SpyerChannel`
- `SpyerChannelState` - A numeric code for the channel's current state, related to SpyerChannelStateDesc
- `SpyerChannelStateDesc`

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
- `SpyerCallerIDNum`
- `SpyerCallerIDName`
- `SpyerConnectedLineNum`
- `SpyerConnectedLineName`
- `SpyerLanguage`
- `SpyerAccountCode`
- `SpyerContext`
- `SpyerExten`
- `SpyerPriority`
- `SpyerUniqueid`
- `SpyerLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `SpyeeChannel`
- `SpyeeChannelState` - A numeric code for the channel's current state, related to SpyeeChannelStateDesc
- `SpyeeChannelStateDesc`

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
- `SpyeeCallerIDNum`
- `SpyeeCallerIDName`
- `SpyeeConnectedLineNum`
- `SpyeeConnectedLineName`
- `SpyeeLanguage`
- `SpyeeAccountCode`
- `SpyeeContext`
- `SpyeeExten`
- `SpyeePriority`
- `SpyeeUniqueid`
- `SpyeeLinkedid` - Uniqueid of the oldest channel associated with this channel.

### Class

CALL

### See Also

- [AMI Events ChanSpyStop](/Asterisk_20_Documentation/API_Documentation/AMI_Events/ChanSpyStop)
- [Dialplan Applications ChanSpy](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ChanSpy)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
