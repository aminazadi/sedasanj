---
title: BridgeList¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeList/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeList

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

- [AMI Actions Bridge](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeDestroy](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeInfo](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeKick)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
