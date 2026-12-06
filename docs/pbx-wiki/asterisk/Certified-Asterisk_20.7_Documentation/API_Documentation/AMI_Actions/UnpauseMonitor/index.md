---
title: UnpauseMonitor¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/UnpauseMonitor/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UnpauseMonitor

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
