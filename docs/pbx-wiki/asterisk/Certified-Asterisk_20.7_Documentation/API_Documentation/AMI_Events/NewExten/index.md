---
title: NewExten¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/NewExten/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# NewExten

### Synopsis

Raised when a channel enters a new context, extension, priority.

### Syntax

```
Event: NewExten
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
Extension: <value>
Application: <value>
AppData: <value>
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
- `Extension` - Deprecated in 12, but kept for backward compatability. Please use 'Exten' instead.
- `Application` - The application about to be executed.
- `AppData` - The data to be passed to the application.

### Class

DIALPLAN

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
