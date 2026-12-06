---
title: CHANNEL_EXISTS()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CHANNEL_EXISTS/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CHANNEL\_EXISTS()

### Synopsis

Checks if the specified channel exists.

### Since

16.22.0, 18.8.0, 19.0.0

### Description

Returns 1 if the channel *name\_or\_uid* exists, 0 if not.

### Syntax

```
CHANNEL_EXISTS(name_or_uid)
```

##### Arguments

- `name_or_uid` - The name or unique ID of the channel to check.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
