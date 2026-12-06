---
title: StartMusicOnHold() - [res_musiconhold]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/StartMusicOnHold/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StartMusicOnHold() - [res\_musiconhold]

### Synopsis

Play Music On Hold.

### Since

1.2.0

### Description

Starts playing music on hold, uses default music class for channel. Starts playing music specified by class. If omitted, the default music source for the channel will be used. Always returns '0'.

### Syntax

```
StartMusicOnHold(class)
```

##### Arguments

- `class`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
