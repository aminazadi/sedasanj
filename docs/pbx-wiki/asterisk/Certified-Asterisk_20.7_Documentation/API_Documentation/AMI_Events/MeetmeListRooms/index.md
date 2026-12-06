---
title: MeetmeListRooms¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/MeetmeListRooms/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetmeListRooms

### Synopsis

Raised in response to a MeetmeListRooms command.

### Syntax

```
Event: MeetmeListRooms
Conference: <value>
Parties: <value>
Marked: <value>
Activity: <value>
Creation: <value>
Locked: <value>
```

##### Arguments

- `Conference` - Conference ID.
- `Parties` - Number of parties in the conference.
- `Marked` - Number of marked users in the conference.
- `Activity` - Total duration of conference in HH:MM:SS format.
- `Creation` - How the conference was created: "Dyanmic" or "Static".
- `Locked` - Whether or not the conference is locked.

### Class

CALL

### See Also

- [AMI Actions MeetmeListRooms](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/MeetmeListRooms)
- [Dialplan Applications MeetMe](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMe)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
