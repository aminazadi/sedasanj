---
title: BridgeTechnologyUnsuspend - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyUnsuspend/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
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

- [AMI Actions BridgeTechnologyList](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyList)
- [AMI Actions BridgeTechnologySuspend](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
