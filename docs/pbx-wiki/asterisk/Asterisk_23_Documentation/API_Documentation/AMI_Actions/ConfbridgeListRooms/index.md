---
title: ConfbridgeListRooms - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ConfbridgeListRooms/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeListRooms - [app\_confbridge]

### Synopsis

List active conferences.

### Since

10.0.0

### Description

Lists data about all active conferences. ConfbridgeListRooms will follow as separate events, followed by a final event called ConfbridgeListRoomsComplete.

### Syntax

```
Action: ConfbridgeListRooms
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
