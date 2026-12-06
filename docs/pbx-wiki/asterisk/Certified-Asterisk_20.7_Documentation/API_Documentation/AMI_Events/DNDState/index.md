---
title: DNDState¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/DNDState/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DNDState

### Synopsis

Raised when the Do Not Disturb state is changed on a DAHDI channel.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
