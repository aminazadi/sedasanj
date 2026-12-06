---
title: MeetmeList¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/MeetmeList/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetmeList

### Synopsis

Raised in response to a MeetmeList command.

### Syntax

```
Event: MeetmeList
Conference: <value>
UserNumber: <value>
CallerIDNum: <value>
CallerIDName: <value>
ConnectedLineNum: <value>
ConnectedLineName: <value>
Channel: <value>
Admin: <value>
Role: <value>
MarkedUser: <value>
Muted: <value>
Talking: <value>
```

##### Arguments

- `Conference` - Conference ID.
- `UserNumber` - User ID.
- `CallerIDNum` - Caller ID number.
- `CallerIDName` - Caller ID name.
- `ConnectedLineNum` - Connected Line number.
- `ConnectedLineName` - Connected Line name.
- `Channel` - Channel name
- `Admin` - Whether or not the user is an admin.
- `Role` - User role. Can be "Listen only", "Talk only", or "Talk and listen".
- `MarkedUser` - Whether or not the user is a marked user.
- `Muted` - Whether or not the user is currently muted.
- `Talking` - Whether or not the user is currently talking.

### Class

CALL

### See Also

- [AMI Actions MeetmeList](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/MeetmeList)
- [Dialplan Applications MeetMe](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMe)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
