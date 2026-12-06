---
title: ConfbridgeList¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ConfbridgeList/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeList

### Synopsis

List participants in a conference.

### Since

10.0.0

### Description

Lists all users in a particular ConfBridge conference. ConfbridgeList will follow as separate events, followed by a final event called ConfbridgeListComplete.

### Syntax

```
Action: ConfbridgeList
ActionID: <value>
Conference: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference` - Conference number.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
