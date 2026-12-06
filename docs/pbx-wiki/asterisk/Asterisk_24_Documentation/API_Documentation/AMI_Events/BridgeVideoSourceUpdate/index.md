---
title: BridgeVideoSourceUpdate - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeVideoSourceUpdate/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeVideoSourceUpdate - [builtin]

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

- [AMI Events BridgeCreate](/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeCreate)
- [AMI Events BridgeDestroy](/Asterisk_24_Documentation/API_Documentation/AMI_Events/BridgeDestroy)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
