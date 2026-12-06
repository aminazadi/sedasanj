---
title: BridgeTechnologyUnsuspend - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyUnsuspend/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeTechnologyUnsuspend - [builtin]

### Synopsis

Unsuspend a bridging technology.

### Since

12.0.0

### Description

Clears a previously suspended bridging technology, which allows subsequently created bridges to use it.

### Syntax

```
Action: BridgeTechnologyUnsuspend
ActionID: <value>
BridgeTechnology: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeTechnology` - The name of the bridging technology to unsuspend.

### See Also

- [AMI Actions BridgeTechnologyList](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyList)
- [AMI Actions BridgeTechnologySuspend](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
