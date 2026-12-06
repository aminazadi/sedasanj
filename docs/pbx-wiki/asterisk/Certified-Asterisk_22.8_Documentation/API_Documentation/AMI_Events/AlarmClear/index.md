---
title: AlarmClear¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/AlarmClear/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AlarmClear

### Synopsis

Raised when an alarm is cleared on a DAHDI channel.

### Since

12.0.0

### Syntax

```
Event: AlarmClear
DAHDIChannel: <value>
```

##### Arguments

- `DAHDIChannel` - The DAHDI channel on which the alarm was cleared.

  Note

  This is not an Asterisk channel identifier.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
