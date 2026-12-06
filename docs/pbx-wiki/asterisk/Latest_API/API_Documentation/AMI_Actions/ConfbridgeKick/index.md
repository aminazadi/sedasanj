---
title: ConfbridgeKick - [app_confbridge]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/ConfbridgeKick/
system: asterisk
component: Latest_API
version: all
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

This documentation was generated from Asterisk branch 23 using version GIT
