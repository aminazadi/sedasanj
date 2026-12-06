---
title: MIXMONITOR()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/MIXMONITOR/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MIXMONITOR()

### Synopsis

Retrieve data pertaining to specific instances of MixMonitor on a channel.

### Description

### Syntax

```
MIXMONITOR(id,key)
```

##### Arguments

- `id` - The unique ID of the MixMonitor instance. The unique ID can be retrieved through the channel variable used as an argument to the *i* option to MixMonitor.
- `key` - The piece of data to retrieve from the MixMonitor.

  - `filename`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
