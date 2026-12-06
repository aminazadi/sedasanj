---
title: StopMonitor¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/StopMonitor/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StopMonitor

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
