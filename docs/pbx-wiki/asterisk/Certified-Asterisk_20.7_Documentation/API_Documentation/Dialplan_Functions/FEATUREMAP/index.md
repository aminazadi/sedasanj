---
title: FEATUREMAP()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/FEATUREMAP/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FEATUREMAP()

### Synopsis

Get or set a feature map to a given value on a specific channel.

### Description

When this function is used as a read, it will get the current digit sequence mapped to the specified feature for this channel. This value will be the one configured in features.conf if a channel specific value has not been set. This function can also be used to set a channel specific value for a feature mapping.

### Syntax

```
FEATUREMAP(feature_name)
```

##### Arguments

- `feature_name` - The allowed values are:

  - `atxfer` - Attended Transfer
  - `blindxfer` - Blind Transfer
  - `automon` - Auto Monitor
  - `disconnect` - Call Disconnect
  - `parkcall` - Park Call
  - `automixmon` - Auto MixMonitor

### See Also

- [Dialplan Functions FEATURE](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/FEATURE)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
