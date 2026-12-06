---
title: DNDState - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/DNDState/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DNDState - [chan\_dahdi]

### Synopsis

Raised when the Do Not Disturb state is changed on a DAHDI channel.

### Since

12.0.0

### Syntax

```
Event: DNDState
DAHDIChannel: <value>
Status: <value>
```

##### Arguments

- `DAHDIChannel` - The DAHDI channel on which DND status changed.

  Note

  This is not an Asterisk channel identifier.
- `Status`

  - `enabled`
  - `disabled`

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
