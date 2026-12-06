---
title: CHANNEL_EXISTS() - [func_channel]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/CHANNEL_EXISTS/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CHANNEL\_EXISTS() - [func\_channel]

### Synopsis

Checks if the specified channel exists.

### Since

16.22.0, 18.8.0

### Description

Returns 1 if the channel *name\_or\_uid* exists, 0 if not.

### Syntax

```
CHANNEL_EXISTS(name_or_uid)
```

##### Arguments

- `name_or_uid` - The name or unique ID of the channel to check.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
