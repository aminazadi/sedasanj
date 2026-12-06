---
title: AgentLogoff - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Events/AgentLogoff/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AgentLogoff - [builtin]

### Synopsis

Raised when an Agent has logged off.

### Since

12.0.0

### Syntax

```
Event: AgentLogoff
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
Agent: <value>
Logintime: <value>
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
- `Agent` - Agent ID of the agent.
- `Logintime` - The number of seconds the agent was logged in.

### Class

AGENT

### See Also

- [AMI Events AgentLogin](/Asterisk_23_Documentation/API_Documentation/AMI_Events/AgentLogin)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
