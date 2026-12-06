---
title: DialEnd¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/DialEnd/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DialEnd

### Synopsis

Raised when a dial action has completed.

### Since

12.0.0

### Syntax

```
Event: DialEnd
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
DestChannel: <value>
DestChannelState: <value>
DestChannelStateDesc: <value>
DestCallerIDNum: <value>
DestCallerIDName: <value>
DestConnectedLineNum: <value>
DestConnectedLineName: <value>
DestLanguage: <value>
DestAccountCode: <value>
DestContext: <value>
DestExten: <value>
DestPriority: <value>
DestUniqueid: <value>
DestLinkedid: <value>
DialStatus: <value>
[Forward: <value>]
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
- `DestChannel`
- `DestChannelState` - A numeric code for the channel's current state, related to DestChannelStateDesc
- `DestChannelStateDesc`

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
- `DestCallerIDNum`
- `DestCallerIDName`
- `DestConnectedLineNum`
- `DestConnectedLineName`
- `DestLanguage`
- `DestAccountCode`
- `DestContext`
- `DestExten`
- `DestPriority`
- `DestUniqueid`
- `DestLinkedid` - Uniqueid of the oldest channel associated with this channel.
- `DialStatus` - The result of the dial operation.

  - `ABORT` - The call was aborted.
  - `ANSWER` - The caller answered.
  - `BUSY` - The caller was busy.
  - `CANCEL` - The caller cancelled the call.
  - `CHANUNAVAIL` - The requested channel is unavailable.
  - `CONGESTION` - The called party is congested.
  - `CONTINUE` - The dial completed, but the caller elected to continue in the dialplan.
  - `GOTO` - The dial completed, but the caller jumped to a dialplan location.  
     If known, the location the caller is jumping to will be appended to the result following a ":".
  - `NOANSWER` - The called party failed to answer.
- `Forward` - If the call was forwarded, where the call was forwarded to.

### Class

CALL

### See Also

- [Dialplan Applications Dial](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Dial)
- [Dialplan Applications Originate](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Originate)
- [AMI Actions Originate](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Originate)
- [AMI Events DialBegin](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/DialBegin)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
