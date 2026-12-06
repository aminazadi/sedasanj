---
title: StopMixMonitor() - [app_mixmonitor]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Applications/StopMixMonitor/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StopMixMonitor() - [app\_mixmonitor]

### Synopsis

Stop recording a call through MixMonitor, and free the recording's file handle.

### Since

1.4.0

### Description

Stops the audio recording that was started with a call to 'MixMonitor()' on the current channel.

### Syntax

```
StopMixMonitor([MixMonitorID])
```

##### Arguments

- `MixMonitorID` - If a valid ID is provided, then this command will stop only that specific MixMonitor.

### See Also

- [Dialplan Applications MixMonitor](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/MixMonitor)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
