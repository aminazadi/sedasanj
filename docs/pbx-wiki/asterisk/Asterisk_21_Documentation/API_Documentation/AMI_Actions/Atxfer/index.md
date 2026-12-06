---
title: Atxfer¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/Atxfer/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Atxfer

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

- [AMI Events AttendedTransfer](/Asterisk_21_Documentation/API_Documentation/AMI_Events/AttendedTransfer)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
