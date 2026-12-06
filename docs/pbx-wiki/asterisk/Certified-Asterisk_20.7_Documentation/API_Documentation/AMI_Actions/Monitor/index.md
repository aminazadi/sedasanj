---
title: Monitor¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/Monitor/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Monitor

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
