---
title: DeviceStateChange¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/DeviceStateChange/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DeviceStateChange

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

- [AMI Events ExtensionStatus](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ExtensionStatus)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
