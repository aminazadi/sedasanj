---
title: BridgeDestroy¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Events/BridgeDestroy/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeDestroy

### Synopsis

Raised when a bridge is destroyed.

### Since

12.0.0

### Syntax

```
Event: BridgeDestroy
BridgeUniqueid: <value>
BridgeType: <value>
BridgeTechnology: <value>
BridgeCreator: <value>
BridgeName: <value>
BridgeNumChannels: <value>
BridgeVideoSourceMode: <value>
[BridgeVideoSource: <value>]
```

##### Arguments

- `BridgeUniqueid`
- `BridgeType` - The type of bridge
- `BridgeTechnology` - Technology in use by the bridge
- `BridgeCreator` - Entity that created the bridge if applicable
- `BridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `BridgeNumChannels` - Number of channels in the bridge
- `BridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `BridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.

### Class

CALL

### See Also

- [AMI Events BridgeCreate](/Asterisk_21_Documentation/API_Documentation/AMI_Events/BridgeCreate)
- [AMI Events BridgeEnter](/Asterisk_21_Documentation/API_Documentation/AMI_Events/BridgeEnter)
- [AMI Events BridgeLeave](/Asterisk_21_Documentation/API_Documentation/AMI_Events/BridgeLeave)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
