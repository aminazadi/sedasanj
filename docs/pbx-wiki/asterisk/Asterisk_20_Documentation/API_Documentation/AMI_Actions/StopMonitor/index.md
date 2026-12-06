---
title: StopMonitor - [res_monitor]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/StopMonitor/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# StopMonitor - [res\_monitor]

### Synopsis

Stop monitoring a channel.

### Since

0.4.0

### Description

This action may be used to end a previously started 'Monitor' action.

### Syntax

```
Action: StopMonitor
ActionID: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The name of the channel monitored.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
