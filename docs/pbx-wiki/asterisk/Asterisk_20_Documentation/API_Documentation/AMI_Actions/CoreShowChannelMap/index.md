---
title: CoreShowChannelMap - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/CoreShowChannelMap/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CoreShowChannelMap - [builtin]

### Synopsis

List all channels connected to the specified channel.

### Since

20.4.0, 18.19.0

### Description

List all channels currently connected to the specified channel. This can be any channel, including Local channels, and Local channels will be followed through to their other half.

### Syntax

```
Action: CoreShowChannelMap
Channel: <value>
```

##### Arguments

- `Channel` - The channel to get the mapping for. Requires a channel name.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
