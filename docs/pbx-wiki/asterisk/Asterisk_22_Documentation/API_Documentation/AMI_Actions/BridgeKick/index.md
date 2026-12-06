---
title: BridgeKick - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeKick/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeKick - [builtin]

### Synopsis

Kick a channel from a bridge.

### Since

12.0.0

### Description

The channel is removed from the bridge.

### Syntax

```
Action: BridgeKick
ActionID: <value>
[BridgeUniqueid: <value>]
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeUniqueid` - The unique ID of the bridge containing the channel to destroy. This parameter can be omitted, or supplied to insure that the channel is not removed from the wrong bridge.
- `Channel` - The channel to kick out of a bridge.

### See Also

- [AMI Actions Bridge](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/Bridge)
- [AMI Actions BridgeDestroy](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeInfo](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeList](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/BridgeList)
- [AMI Events BridgeLeave](/Asterisk_22_Documentation/API_Documentation/AMI_Events/BridgeLeave)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
