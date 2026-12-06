---
title: MeetMeCount() - [app_meetme]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/MeetMeCount/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetMeCount() - [app\_meetme]

### Synopsis

MeetMe participant count.

### Since

0.1.12

### Description

Plays back the number of users in the specified MeetMe conference. If *var* is specified, playback will be skipped and the value will be returned in the variable. Upon application completion, MeetMeCount will hangup the channel, unless priority 'n+1' exists, in which case priority progress will continue.

### Syntax

```
MeetMeCount(confno,[var])
```

##### Arguments

- `confno` - Conference number.
- `var`

### See Also

- [Dialplan Applications MeetMe](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/MeetMe)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
