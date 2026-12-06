---
title: ConfbridgeStopRecord¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ConfbridgeStopRecord/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeStopRecord

### Synopsis

Raised when a conference that was recording stops recording.

### Since

12.0.0

### Syntax

```
Event: ConfbridgeStopRecord
Conference: <value>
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

- `Conference` - The name of the Confbridge conference.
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

- [AMI Events ConfbridgeRecord](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ConfbridgeRecord)
- [Dialplan Applications ConfBridge](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ConfBridge)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
