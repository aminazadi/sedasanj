---
title: MeetmeList¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/MeetmeList/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetmeList

### Synopsis

List participants in a conference.

### Since

1.6.0

### Description

Lists all users in a particular MeetMe conference. MeetmeList will follow as separate events, followed by a final event called MeetmeListComplete.

### Syntax

```
Action: MeetmeList
ActionID: <value>
[Conference: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Conference` - Conference number.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
