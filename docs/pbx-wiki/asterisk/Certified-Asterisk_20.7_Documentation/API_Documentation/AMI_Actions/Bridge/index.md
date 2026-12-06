---
title: Bridge¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/Bridge/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Bridge

### Synopsis

Bridge two channels already in the PBX.

### Since

1.6.0

### Description

Bridge together two channels already in the PBX.

### Syntax

```
Action: Bridge
ActionID: <value>
Channel1: <value>
Channel2: <value>
Tone: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel1` - Channel to Bridge to Channel2.
- `Channel2` - Channel to Bridge to Channel1.
- `Tone` - Play courtesy tone to Channel 2.

  - `no`
  - `Channel1`
  - `Channel2`
  - `Both`

### See Also

- [Dialplan Applications Bridge](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Bridge)
- [AMI Events BridgeCreate](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/BridgeCreate)
- [AMI Events BridgeEnter](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/BridgeEnter)
- [AMI Actions BridgeDestroy](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeInfo](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/BridgeList)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
