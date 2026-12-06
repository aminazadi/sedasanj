---
title: BridgeTechnologyUnsuspend¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyUnsuspend/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BridgeTechnologyUnsuspend

### Synopsis

Unsuspend a bridging technology.

### Since

12.0.0

### Description

Clears a previously suspended bridging technology, which allows subsequently created bridges to use it.

### Syntax

```
Action: BridgeTechnologyUnsuspend
ActionID: <value>
BridgeTechnology: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `BridgeTechnology` - The name of the bridging technology to unsuspend.

### See Also

- [AMI Actions BridgeTechnologyList](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyList)
- [AMI Actions BridgeTechnologySuspend](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
