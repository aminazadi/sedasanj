---
title: ConfbridgeKick - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/ConfbridgeKick/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeKick - [app\_confbridge]

### Synopsis

Kick a Confbridge user.

### Since

10.0.0

### Description

### Syntax

```
Action: ConfbridgeKick
ActionID: <value>
Conference: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference`
- `Channel` - If this parameter is "all", all channels will be kicked from the conference.  
   If this parameter is "participants", all non-admin channels will be kicked from the conference.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
