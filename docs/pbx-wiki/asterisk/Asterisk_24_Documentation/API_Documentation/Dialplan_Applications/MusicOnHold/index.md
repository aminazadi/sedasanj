---
title: MusicOnHold() - [res_musiconhold]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/MusicOnHold/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MusicOnHold() - [res\_musiconhold]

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

This documentation was generated from Asterisk branch 24 using version GIT
