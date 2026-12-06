---
title: UnpauseMonitor - [res_monitor]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/UnpauseMonitor/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# UnpauseMonitor - [res\_monitor]

### Synopsis

Unpause monitoring of a channel.

### Since

1.4.0

### Description

This action may be used to re-enable recording of a channel after calling PauseMonitor.

### Syntax

```
Action: UnpauseMonitor
ActionID: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Used to specify the channel to record.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
