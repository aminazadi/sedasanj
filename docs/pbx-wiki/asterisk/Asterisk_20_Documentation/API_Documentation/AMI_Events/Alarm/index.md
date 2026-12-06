---
title: Alarm - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/Alarm/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Alarm - [chan\_dahdi]

### Synopsis

Raised when an alarm is set on a DAHDI channel.

### Since

12.0.0

### Syntax

```
Event: Alarm
DAHDIChannel: <value>
Alarm: <value>
```

##### Arguments

- `DAHDIChannel` - The channel on which the alarm occurred.

  Note

  This is not an Asterisk channel identifier.
- `Alarm` - A textual description of the alarm that occurred.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
