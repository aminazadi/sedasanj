---
title: Originate¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Originate/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Originate

### Synopsis

Originate a call.

### Since

0.2.0

### Description

Generates an outgoing call to a *Extension*/*Context*/*Priority* or *Application*/*Data*

### Syntax

```
Action: Originate
ActionID: <value>
Channel: <value>
Exten: <value>
Context: <value>
Priority: <value>
Application: <value>
Data: <value>
Timeout: <value>
CallerID: <value>
Variable: <value>
Account: <value>
EarlyMedia: <value>
Async: <value>
Codecs: <value>
ChannelId: <value>
OtherChannelId: <value>
PreDialGoSub: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Channel name to call.
- `Exten` - Extension to use (requires 'Context' and 'Priority')
- `Context` - Context to use (requires 'Exten' and 'Priority')
- `Priority` - Priority to use (requires 'Exten' and 'Context')
- `Application` - Application to execute.
- `Data` - Data to use (requires 'Application').
- `Timeout` - How long to wait for call to be answered (in ms.).
- `CallerID` - Caller ID to be set on the outgoing channel.
- `Variable` - Channel variable to set, multiple Variable: headers are allowed.
- `Account` - Account code.
- `EarlyMedia` - Set to 'true' to force call bridge on early media..
- `Async` - Set to 'true' for fast origination.
- `Codecs` - Comma-separated list of codecs to use for this call.
- `ChannelId` - Channel UniqueId to be set on the channel.
- `OtherChannelId` - Channel UniqueId to be set on the second local channel.
- `PreDialGoSub` - PreDialGoSub Context,Extension,Priority to set options/headers needed before start the outgoing extension

### See Also

- [AMI Events OriginateResponse](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/OriginateResponse)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
