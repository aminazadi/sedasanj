---
title: PauseMonitor - [res_monitor]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PauseMonitor/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# PauseMonitor - [res\_monitor]

### Synopsis

Pause monitoring of a channel.

### Since

1.4.0

### Description

This action may be used to temporarily stop the recording of a channel.

### Syntax

```
Action: PauseMonitor
ActionID: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Used to specify the channel to record.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
