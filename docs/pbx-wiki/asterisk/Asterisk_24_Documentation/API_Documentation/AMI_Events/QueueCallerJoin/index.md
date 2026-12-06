---
title: QueueCallerJoin - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/QueueCallerJoin/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueCallerJoin - [app\_queue]

### Synopsis

Raised when a caller joins a Queue.

### Since

12.0.0

### Syntax

```
Event: QueueCallerJoin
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
Queue: <value>
Position: <value>
Count: <value>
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
- `Queue` - The name of the queue.
- `Position` - This channel's current position in the queue.
- `Count` - The total number of channels in the queue.

### Class

AGENT

### See Also

- [AMI Events QueueCallerLeave](/Asterisk_24_Documentation/API_Documentation/AMI_Events/QueueCallerLeave)
- [Dialplan Applications Queue](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Queue)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
