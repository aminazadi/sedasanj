---
title: ConfbridgeSetSingleVideoSrc¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ConfbridgeSetSingleVideoSrc/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeSetSingleVideoSrc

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
