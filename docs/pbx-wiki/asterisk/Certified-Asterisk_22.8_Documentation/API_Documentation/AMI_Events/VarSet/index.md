---
title: VarSet¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/VarSet/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VarSet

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

- [Dialplan Applications Gosub](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [AGI Commands gosub](/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/gosub)
- [Dialplan Functions LOCAL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOCAL)
- [Dialplan Functions LOCAL\_PEEK](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/LOCAL_PEEK)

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

- [Dialplan Functions SHARED](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SHARED)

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
