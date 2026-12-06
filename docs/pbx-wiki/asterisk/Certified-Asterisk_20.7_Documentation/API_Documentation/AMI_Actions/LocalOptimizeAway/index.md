---
title: LocalOptimizeAway¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/LocalOptimizeAway/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LocalOptimizeAway

### Synopsis

Optimize away a local channel when possible.

### Since

1.8.0

### Description

A local channel created with "/n" will not automatically optimize away. Calling this command on the local channel will clear that flag and allow it to optimize away if it's bridged or when it becomes bridged.

### Syntax

```
Action: LocalOptimizeAway
ActionID: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The channel name to optimize away.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
