---
title: MeetmeListRooms - [app_meetme]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/MeetmeListRooms/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetmeListRooms - [app\_meetme]

### Synopsis

List active conferences.

### Since

10.0.0

### Description

Lists data about all active conferences. MeetmeListRooms will follow as separate events, followed by a final event called MeetmeListRoomsComplete.

### Syntax

```
Action: MeetmeListRooms
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
