---
title: BridgeDestroy¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeDestroy/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeDestroy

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

- [AMI Actions Bridge](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeInfo](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeList)
- [AMI Events BridgeDestroy](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/BridgeDestroy)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
