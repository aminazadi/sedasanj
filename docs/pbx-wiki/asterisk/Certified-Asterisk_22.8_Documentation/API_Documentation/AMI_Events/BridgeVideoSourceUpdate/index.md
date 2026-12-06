---
title: BridgeVideoSourceUpdate¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/BridgeVideoSourceUpdate/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeVideoSourceUpdate

### Synopsis

Raised when the channel that is the source of video in a bridge changes.

### Since

13.13.0, 14.2.0

### Syntax

```
Event: BridgeVideoSourceUpdate
BridgeUniqueid: <value>
BridgeType: <value>
BridgeTechnology: <value>
BridgeCreator: <value>
BridgeName: <value>
BridgeNumChannels: <value>
BridgeVideoSourceMode: <value>
[BridgeVideoSource: <value>]
BridgePreviousVideoSource: <value>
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
- `BridgePreviousVideoSource` - The unique ID of the channel that was the video source.

### Class

CALL

### See Also

- [AMI Events BridgeCreate](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/BridgeCreate)
- [AMI Events BridgeDestroy](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/BridgeDestroy)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
