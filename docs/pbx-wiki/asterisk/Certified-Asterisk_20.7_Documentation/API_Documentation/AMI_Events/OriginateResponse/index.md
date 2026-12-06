---
title: OriginateResponse¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/OriginateResponse/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# OriginateResponse

### Synopsis

Raised in response to an Originate command.

### Syntax

```
Event: OriginateResponse
[ActionID: <value>]
Response: <value>
Channel: <value>
Context: <value>
Exten: <value>
Application: <value>
Data: <value>
Reason: <value>
Uniqueid: <value>
CallerIDNum: <value>
CallerIDName: <value>
```

##### Arguments

- `ActionID`
- `Response`

  - `Failure`
  - `Success`
- `Channel`
- `Context`
- `Exten`
- `Application`
- `Data`
- `Reason`
- `Uniqueid`
- `CallerIDNum`
- `CallerIDName`

### Class

CALL

### See Also

- [AMI Actions Originate](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/Originate)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
