---
title: BridgeTechnologySuspend - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeTechnologySuspend - [builtin]

### Synopsis

Suspend a bridging technology.

### Since

12.0.0

### Description

Marks a bridging technology as suspended, which prevents subsequently created bridges from using it.

### Syntax

```
Action: BridgeTechnologySuspend
ActionID: <value>
BridgeTechnology: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeTechnology` - The name of the bridging technology to suspend.

### See Also

- [AMI Actions BridgeTechnologySuspend](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend)
- [AMI Actions BridgeTechnologyUnsuspend](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyUnsuspend)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
