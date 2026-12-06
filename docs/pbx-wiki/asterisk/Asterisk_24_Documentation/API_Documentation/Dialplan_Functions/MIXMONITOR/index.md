---
title: MIXMONITOR() - [app_mixmonitor]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/MIXMONITOR/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MIXMONITOR() - [app\_mixmonitor]

### Synopsis

Retrieve data pertaining to specific instances of MixMonitor on a channel.

### Since

13.0.0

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

This documentation was generated from Asterisk branch 24 using version GIT
