---
title: StartMusicOnHold()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/StartMusicOnHold/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# StartMusicOnHold()

### Synopsis

Play Music On Hold.

### Description

Starts playing music on hold, uses default music class for channel. Starts playing music specified by class. If omitted, the default music source for the channel will be used. Always returns '0'.

### Syntax

```
StartMusicOnHold(class)
```

##### Arguments

- `class`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
