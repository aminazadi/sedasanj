---
title: Monitor - [res_monitor]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/Monitor/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Monitor - [res\_monitor]

### Synopsis

Monitor a channel.

### Since

0.4.0

### Description

This action may be used to record the audio on a specified channel.

### Syntax

```
Action: Monitor
ActionID: <value>
Channel: <value>
File: <value>
Format: <value>
Mix: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - Used to specify the channel to record.
- `File` - Is the name of the file created in the monitor spool directory. Defaults to the same name as the channel (with slashes replaced with dashes).
- `Format` - Is the audio recording format. Defaults to 'wav'.
- `Mix` - Boolean parameter as to whether to mix the input and output channels together after the recording is finished.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
