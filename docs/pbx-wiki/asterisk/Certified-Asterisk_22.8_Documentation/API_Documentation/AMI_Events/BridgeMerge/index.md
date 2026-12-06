---
title: BridgeMerge¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/BridgeMerge/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeMerge

### Synopsis

Raised when two bridges are merged.

### Since

16.24.0, 18.10.0, 19.2.0

### Syntax

```
Event: BridgeMerge
ToBridgeUniqueid: <value>
ToBridgeType: <value>
ToBridgeTechnology: <value>
ToBridgeCreator: <value>
ToBridgeName: <value>
ToBridgeNumChannels: <value>
ToBridgeVideoSourceMode: <value>
[ToBridgeVideoSource: <value>]
FromBridgeUniqueid: <value>
FromBridgeType: <value>
FromBridgeTechnology: <value>
FromBridgeCreator: <value>
FromBridgeName: <value>
FromBridgeNumChannels: <value>
FromBridgeVideoSourceMode: <value>
[FromBridgeVideoSource: <value>]
```

##### Arguments

- `ToBridgeUniqueid`
- `ToBridgeType` - The type of bridge
- `ToBridgeTechnology` - Technology in use by the bridge
- `ToBridgeCreator` - Entity that created the bridge if applicable
- `ToBridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `ToBridgeNumChannels` - Number of channels in the bridge
- `ToBridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `ToBridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.
- `FromBridgeUniqueid`
- `FromBridgeType` - The type of bridge
- `FromBridgeTechnology` - Technology in use by the bridge
- `FromBridgeCreator` - Entity that created the bridge if applicable
- `FromBridgeName` - Name used to refer to the bridge by its BridgeCreator if applicable
- `FromBridgeNumChannels` - Number of channels in the bridge
- `FromBridgeVideoSourceMode` -

  - `none`
  - `talker`
  - `single` The video source mode for the bridge.
- `FromBridgeVideoSource` - If there is a video source for the bridge, the unique ID of the channel that is the video source.

### Class

CALL

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
