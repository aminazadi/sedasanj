---
title: BridgeDestroy - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeDestroy/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# BridgeDestroy - [builtin]

### Synopsis

Destroy a bridge.

### Since

12.0.0

### Description

Deletes the bridge, causing channels to continue or hang up.

### Syntax

```
Action: BridgeDestroy
ActionID: <value>
BridgeUniqueid: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeUniqueid` - The unique ID of the bridge to destroy.

### See Also

- [AMI Actions Bridge](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeInfo](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeList)
- [AMI Events BridgeDestroy](/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeDestroy)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
