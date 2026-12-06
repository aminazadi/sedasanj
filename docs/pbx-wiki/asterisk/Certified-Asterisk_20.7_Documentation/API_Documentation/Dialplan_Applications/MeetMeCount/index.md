---
title: MeetMeCount()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMeCount/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MeetMeCount()

### Synopsis

MeetMe participant count.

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

- [Dialplan Applications MeetMe](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMe)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
