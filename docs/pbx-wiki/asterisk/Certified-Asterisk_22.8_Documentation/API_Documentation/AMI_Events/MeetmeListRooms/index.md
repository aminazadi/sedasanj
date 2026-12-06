---
title: MeetmeListRooms¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/MeetmeListRooms/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetmeListRooms

### Synopsis

Raised in response to a MeetmeListRooms command.

### Since

16.29.0, 18.15.0, 19.7.0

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
- `Creation` - How the conference was created: "Dynamic" or "Static".
- `Locked` - Whether or not the conference is locked.

### Class

CALL

### See Also

- [AMI Actions MeetmeListRooms](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/MeetmeListRooms)
- [Dialplan Applications MeetMe](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MeetMe)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
