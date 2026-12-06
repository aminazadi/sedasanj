---
title: AsyncAGIExec - [res_agi]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/AsyncAGIExec/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# AsyncAGIExec - [res\_agi]

### Synopsis

Raised when AsyncAGI completes an AGI command.

### Since

12.0.0

### Syntax

```
Event: AsyncAGIExec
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
[CommandID: <value>]
Result: <value>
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
- `CommandID` - Optional command ID sent by the AsyncAGI server to identify the command.
- `Result` - URL encoded result string from the executed AGI command.

### Class

AGI

### See Also

- [AMI Events AsyncAGIStart](/Asterisk_20_Documentation/API_Documentation/AMI_Events/AsyncAGIStart)
- [AMI Events AsyncAGIEnd](/Asterisk_20_Documentation/API_Documentation/AMI_Events/AsyncAGIEnd)
- [Dialplan Applications AGI](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/AGI)
- [AMI Actions AGI](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/AGI)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
