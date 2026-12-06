---
title: DeviceStateChange - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Events/DeviceStateChange/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DeviceStateChange - [builtin]

### Synopsis

Raised when a device state changes

### Since

13.0.0

### Description

This differs from the 'ExtensionStatus' event because this event is raised for all device state changes, not only for changes that affect dialplan hints.

### Syntax

```
Event: DeviceStateChange
Device: <value>
State: <value>
```

##### Arguments

- `Device` - The device whose state has changed
- `State` - The new state of the device

### Class

CALL

### See Also

- [AMI Events ExtensionStatus](/Asterisk_23_Documentation/API_Documentation/AMI_Events/ExtensionStatus)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
