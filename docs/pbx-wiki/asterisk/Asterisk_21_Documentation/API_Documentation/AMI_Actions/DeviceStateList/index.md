---
title: DeviceStateList¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/DeviceStateList/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DeviceStateList

### Synopsis

List the current known device states.

### Since

13.0.0

### Description

This will list out all known device states in a sequence of *DeviceStateChange* events. When finished, a *DeviceStateListComplete* event will be emitted.

### Syntax

```
Action: DeviceStateList
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### See Also

- [AMI Events DeviceStateChange](/Asterisk_21_Documentation/API_Documentation/AMI_Events/DeviceStateChange)
- [Dialplan Functions DEVICE\_STATE](/Asterisk_21_Documentation/API_Documentation/Dialplan_Functions/DEVICE_STATE)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
