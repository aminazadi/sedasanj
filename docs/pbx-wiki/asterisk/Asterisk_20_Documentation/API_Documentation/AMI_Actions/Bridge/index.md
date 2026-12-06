---
title: Bridge - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Bridge/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Bridge - [builtin]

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

- [Dialplan Applications Bridge](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Bridge)
- [AMI Events BridgeCreate](/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeCreate)
- [AMI Events BridgeEnter](/Asterisk_20_Documentation/API_Documentation/AMI_Events/BridgeEnter)
- [AMI Actions BridgeDestroy](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeDestroy)
- [AMI Actions BridgeInfo](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeInfo)
- [AMI Actions BridgeKick](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeKick)
- [AMI Actions BridgeList](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/BridgeList)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
