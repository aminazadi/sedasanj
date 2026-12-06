---
title: BridgeInfoComplete - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Events/BridgeInfoComplete/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeInfoComplete - [builtin]

### Synopsis

Information about a bridge.

### Since

13.0.0

### Syntax

```
Event: BridgeInfoComplete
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

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
