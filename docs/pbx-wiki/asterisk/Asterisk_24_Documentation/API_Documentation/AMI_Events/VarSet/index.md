---
title: VarSet - [app_stack]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/VarSet/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VarSet - [app\_stack]

### Synopsis

Raised when a variable local to the gosub stack frame is set due to a subroutine call.

### Since

12.0.0

### Syntax

```
Event: VarSet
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
Variable: <value>
Value: <value>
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
- `Variable` - The LOCAL variable being set.

  Note

  The variable name will always be enclosed with 'LOCAL()'
- `Value` - The new value of the variable.

### Class

DIALPLAN

### See Also

- [Dialplan Applications Gosub](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [AGI Commands gosub](/Asterisk_24_Documentation/API_Documentation/AGI_Commands/gosub)
- [Dialplan Functions LOCAL](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/LOCAL)
- [Dialplan Functions LOCAL\_PEEK](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/LOCAL_PEEK)

### Synopsis

Raised when a variable is shared between channels.

### Since

12.0.0

### Syntax

```
Event: VarSet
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
Variable: <value>
Value: <value>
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
- `Variable` - The SHARED variable being set.

  Note

  The variable name will always be enclosed with 'SHARED()'
- `Value` - The new value of the variable.

### Class

DIALPLAN

### See Also

- [Dialplan Functions SHARED](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/SHARED)

### Synopsis

Raised when a variable is set to a particular value.

### Since

12.0.0

### Syntax

```
Event: VarSet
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
Variable: <value>
Value: <value>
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
- `Variable` - The variable being set.
- `Value` - The new value of the variable.

### Class

DIALPLAN

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
