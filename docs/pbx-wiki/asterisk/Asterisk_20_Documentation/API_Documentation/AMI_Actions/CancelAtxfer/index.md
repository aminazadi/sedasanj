---
title: CancelAtxfer - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/CancelAtxfer/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CancelAtxfer - [builtin]

### Synopsis

Cancel an attended transfer.

### Since

15.1.0, 14.7.0, 13.18.0

### Description

Cancel an attended transfer. Note, this uses the configured cancel attended transfer feature option (atxferabort) to cancel the transfer. If not available this action will fail.

### Syntax

```
Action: CancelAtxfer
ActionID: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The transferer channel.

### See Also

- [AMI Events AttendedTransfer](/Asterisk_20_Documentation/API_Documentation/AMI_Events/AttendedTransfer)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
