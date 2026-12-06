---
title: BridgeDestroy - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeDestroy/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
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

- [AMI Actions Bridge](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeInfo](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/BridgeList)
- [AMI Events BridgeDestroy](/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeDestroy)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
