---
title: ConfbridgeSetSingleVideoSrc - [app_confbridge]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/ConfbridgeSetSingleVideoSrc/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeSetSingleVideoSrc - [app\_confbridge]

### Synopsis

Set a conference user as the single video source distributed to all other participants.

### Since

10.0.0

### Description

### Syntax

```
Action: ConfbridgeSetSingleVideoSrc
ActionID: <value>
Conference: <value>
Channel: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference`
- `Channel` - If this parameter is not a complete channel name, the first channel with this prefix will be used.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
