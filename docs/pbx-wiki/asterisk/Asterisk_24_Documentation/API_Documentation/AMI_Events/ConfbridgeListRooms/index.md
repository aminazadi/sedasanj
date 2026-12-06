---
title: ConfbridgeListRooms - [app_confbridge]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/ConfbridgeListRooms/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ConfbridgeListRooms - [app\_confbridge]

### Synopsis

Raised as part of the ConfbridgeListRooms action response list.

### Since

16.29.0, 18.15.0, 19.7.0

### Syntax

```
Event: ConfbridgeListRooms
Conference: <value>
Parties: <value>
Marked: <value>
Locked: <value>
Muted: <value>
```

##### Arguments

- `Conference` - The name of the Confbridge conference.
- `Parties` - Number of users in the conference.  
   This includes both active and waiting users.
- `Marked` - Number of marked users in the conference.
- `Locked` - Is the conference locked?

  - `Yes`
  - `No`
- `Muted` - Is the conference muted?

  - `Yes`
  - `No`

### Class

REPORTING

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
