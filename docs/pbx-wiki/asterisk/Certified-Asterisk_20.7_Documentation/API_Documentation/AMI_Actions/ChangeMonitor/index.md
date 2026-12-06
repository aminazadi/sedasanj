---
title: ChangeMonitor¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ChangeMonitor/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ChangeMonitor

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
