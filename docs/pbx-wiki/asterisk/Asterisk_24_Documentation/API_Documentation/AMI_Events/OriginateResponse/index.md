---
title: OriginateResponse - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/OriginateResponse/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# OriginateResponse - [builtin]

### Synopsis

Raised in response to an Originate command.

### Since

18.26.0, 20.11.0, 21.6.0, 22.1.0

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

- [AMI Actions Originate](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/Originate)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
