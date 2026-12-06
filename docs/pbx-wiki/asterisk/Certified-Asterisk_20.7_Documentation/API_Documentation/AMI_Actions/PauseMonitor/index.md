---
title: PauseMonitor¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/PauseMonitor/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PauseMonitor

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
