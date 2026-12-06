---
title: Atxfer¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Atxfer/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

- [AMI Events AttendedTransfer](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AttendedTransfer)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
