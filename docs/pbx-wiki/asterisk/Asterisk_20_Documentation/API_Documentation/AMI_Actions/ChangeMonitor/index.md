---
title: ChangeMonitor - [res_monitor]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/ChangeMonitor/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ChangeMonitor - [res\_monitor]

### Synopsis

Change monitoring filename of a channel.

### Since

0.4.0

### Description

This action may be used to change the file started by a previous 'Monitor' action.

### Syntax

```
Action: ChangeMonitor
ActionID: <value>
Channel: <value>
File: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Used to specify the channel to record.
- `File` - Is the new name of the file created in the monitor spool directory.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
