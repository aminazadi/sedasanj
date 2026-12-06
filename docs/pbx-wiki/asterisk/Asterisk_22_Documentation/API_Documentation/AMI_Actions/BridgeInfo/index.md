---
title: BridgeInfo - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeInfo/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeInfo - [builtin]

### Synopsis

Get information about a bridge.

### Since

12.0.0

### Description

Returns detailed information about a bridge and the channels in it.

### Syntax

```
Action: BridgeInfo
ActionID: <value>
BridgeUniqueid: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeUniqueid` - The unique ID of the bridge about which to retrieve information.

### See Also

- [AMI Actions Bridge](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeDestroy](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeKick](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeList)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
