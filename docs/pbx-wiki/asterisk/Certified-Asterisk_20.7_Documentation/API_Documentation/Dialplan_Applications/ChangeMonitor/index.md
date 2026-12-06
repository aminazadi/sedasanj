---
title: ChangeMonitor()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ChangeMonitor/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ChangeMonitor()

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
