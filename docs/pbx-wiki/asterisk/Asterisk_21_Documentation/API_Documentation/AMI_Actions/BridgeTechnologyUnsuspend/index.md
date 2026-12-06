---
title: BridgeTechnologyUnsuspend¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyUnsuspend/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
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

- [AMI Actions BridgeTechnologyList](/Asterisk_21_Documentation/API_Documentation/AMI_Actions/BridgeTechnologyList)
- [AMI Actions BridgeTechnologySuspend](/Asterisk_21_Documentation/API_Documentation/AMI_Actions/BridgeTechnologySuspend)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
