---
title: AlarmClear - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/AlarmClear/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AlarmClear - [chan\_dahdi]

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

This documentation was generated from Asterisk branch 24 using version GIT
