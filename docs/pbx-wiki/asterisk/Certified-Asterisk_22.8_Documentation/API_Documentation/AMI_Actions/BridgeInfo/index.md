---
title: BridgeInfo¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeInfo/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeInfo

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

- [AMI Actions Bridge](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeDestroy](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeKick](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeList)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
