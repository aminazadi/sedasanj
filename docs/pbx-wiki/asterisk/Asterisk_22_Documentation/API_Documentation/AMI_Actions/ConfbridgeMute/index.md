---
title: ConfbridgeMute - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/ConfbridgeMute/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeMute - [app\_confbridge]

### Synopsis

Mute a Confbridge user.

### Since

10.0.0

### Description

### Syntax

```
Action: ConfbridgeMute
ActionID: <value>
Conference: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference`
- `Channel` - If this parameter is not a complete channel name, the first channel with this prefix will be used.  
   If this parameter is "all", all channels will be muted.  
   If this parameter is "participants", all non-admin channels will be muted.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
