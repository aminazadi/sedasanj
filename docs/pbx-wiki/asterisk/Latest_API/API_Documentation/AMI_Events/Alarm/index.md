---
title: Alarm - [chan_dahdi]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/Alarm/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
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

This documentation was generated from Asterisk branch 23 using version GIT
