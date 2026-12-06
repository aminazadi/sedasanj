---
title: Atxfer - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Atxfer/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Atxfer - [builtin]

### Synopsis

Attended transfer.

### Since

1.6.1.0

### Description

Attended transfer.

### Syntax

```
Action: Atxfer
ActionID: <value>
Channel: <value>
Exten: <value>
Context: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Transferer's channel.
- `Exten` - Extension to transfer to.
- `Context` - Context to transfer to.

### See Also

- [AMI Events AttendedTransfer](/Asterisk_20_Documentation/API_Documentation/AMI_Events/AttendedTransfer)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
