---
title: ChangeMonitor() - [res_monitor]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ChangeMonitor/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ChangeMonitor() - [res\_monitor]

### Synopsis

Change monitoring filename of a channel.

### Description

Changes monitoring filename of a channel. Has no effect if the channel is not monitored.

### Syntax

```
ChangeMonitor(filename_base)
```

##### Arguments

- `filename_base` - The new filename base to use for monitoring this channel.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
