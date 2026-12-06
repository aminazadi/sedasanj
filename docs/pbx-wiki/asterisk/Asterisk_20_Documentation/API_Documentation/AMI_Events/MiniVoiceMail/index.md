---
title: MiniVoiceMail - [app_minivm]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/MiniVoiceMail/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# MiniVoiceMail - [app\_minivm]

### Synopsis

Raised when a notification is sent out by a MiniVoiceMail application

### Since

12.0.0

### Syntax

```
Event: MiniVoiceMail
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
Action: <value>
Mailbox: <value>
Counter: <value>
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
- `Action` - What action was taken. Currently, this will always be 'SentNotification'
- `Mailbox` - The mailbox that the notification was about, specified as 'mailbox'@'context'
- `Counter` - A message counter derived from the 'MVM\_COUNTER' channel variable.

### Class

CALL

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
