---
title: BridgeList - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeList/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# BridgeList - [builtin]

### Synopsis

Get a list of bridges in the system.

### Since

12.0.0

### Description

Returns a list of bridges, optionally filtering on a bridge type.

### Syntax

```
Action: BridgeList
ActionID: <value>
BridgeType: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeType` - Optional type for filtering the resulting list of bridges.

### See Also

- [AMI Actions Bridge](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeDestroy](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeInfo](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeKick)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
