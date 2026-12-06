---
title: HOLD_INTERCEPT() - [func_holdintercept]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/HOLD_INTERCEPT/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HOLD\_INTERCEPT() - [func\_holdintercept]

### Synopsis

Intercepts hold frames on a channel and raises an event instead of passing the frame on

### Since

13.7.0

### Description

### Syntax

```
HOLD_INTERCEPT(action)
```

##### Arguments

- `action`

  - `remove` - W/O. Removes the hold interception function.
  - `set` - W/O. Enable hold interception on the channel. When enabled, the channel will intercept any hold action that is signalled from the device, and instead simply raise an event (AMI/ARI) indicating that the channel wanted to put other parties on hold.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
