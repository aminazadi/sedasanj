---
title: MusicOnHold()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MusicOnHold/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MusicOnHold()

### Synopsis

Play Music On Hold indefinitely.

### Since

0.1.12

### Description

Plays hold music specified by class. If omitted, the default music source for the channel will be used. Change the default class with Set(CHANNEL(musicclass)=...). If duration is given, hold music will be played specified number of seconds. If duration is omitted, music plays indefinitely. Returns '0' when done, '-1' on hangup.

This application does not automatically answer and should be preceeded by an application such as Answer() or Progress().

### Syntax

```
MusicOnHold(class,[duration])
```

##### Arguments

- `class`
- `duration`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
