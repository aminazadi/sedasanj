---
title: ConfbridgeUnmute - [app_confbridge]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/ConfbridgeUnmute/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeUnmute - [app\_confbridge]

### Synopsis

Unmute a Confbridge user.

### Since

10.0.0

### Description

### Syntax

```
Action: ConfbridgeUnmute
ActionID: <value>
Conference: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference`
- `Channel` - If this parameter is not a complete channel name, the first channel with this prefix will be used.  
   If this parameter is "all", all channels will be unmuted.  
   If this parameter is "participants", all non-admin channels will be unmuted.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
