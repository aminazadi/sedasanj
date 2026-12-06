---
title: FAXStats - [res_fax]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/FAXStats/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FAXStats - [res\_fax]

### Synopsis

Raised in response to FAXStats manager command

### Since

13.0.0

### Syntax

```
Event: FAXStats
[ActionID: <value>]
CurrentSessions: <value>
ReservedSessions: <value>
TransmitAttempts: <value>
ReceiveAttempts: <value>
CompletedFAXes: <value>
FailedFAXes: <value>
```

##### Arguments

- `ActionID`
- `CurrentSessions` - Number of active FAX sessions
- `ReservedSessions` - Number of reserved FAX sessions
- `TransmitAttempts` - Total FAX sessions for which Asterisk is/was the transmitter
- `ReceiveAttempts` - Total FAX sessions for which Asterisk is/was the recipient
- `CompletedFAXes` - Total FAX sessions which have been completed successfully
- `FailedFAXes` - Total FAX sessions which failed to complete successfully

### Class

REPORTING

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
