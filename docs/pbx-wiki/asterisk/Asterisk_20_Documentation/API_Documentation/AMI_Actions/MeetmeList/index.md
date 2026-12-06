---
title: MeetmeList - [app_meetme]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/MeetmeList/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# MeetmeList - [app\_meetme]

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

This documentation was generated from Asterisk branch 20 using version GIT
