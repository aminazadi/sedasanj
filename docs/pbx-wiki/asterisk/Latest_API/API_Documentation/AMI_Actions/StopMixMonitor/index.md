---
title: StopMixMonitor - [app_mixmonitor]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/StopMixMonitor/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StopMixMonitor - [app\_mixmonitor]

### Synopsis

Stop recording a call through MixMonitor, and free the recording's file handle.

### Since

11.0.0

### Description

This action stops the audio recording that was started with the 'MixMonitor' action on the current channel.

### Syntax

```
Action: StopMixMonitor
ActionID: <value>
Channel: <value>
[MixMonitorID: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Channel` - The name of the channel monitored.
- `MixMonitorID` - If a valid ID is provided, then this command will stop only that specific MixMonitor.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
