---
title: BridgeTechnologySuspend¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeTechnologySuspend

### Synopsis

Suspend a bridging technology.

### Since

12.0.0

### Description

Marks a bridging technology as suspended, which prevents subsequently created bridges from using it.

### Syntax

```
Action: BridgeTechnologySuspend
ActionID: <value>
BridgeTechnology: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeTechnology` - The name of the bridging technology to suspend.

### See Also

- [AMI Actions BridgeTechnologySuspend](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend)
- [AMI Actions BridgeTechnologyUnsuspend](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyUnsuspend)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
