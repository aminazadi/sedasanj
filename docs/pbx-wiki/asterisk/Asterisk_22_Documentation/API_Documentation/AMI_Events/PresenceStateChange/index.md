---
title: PresenceStateChange - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/PresenceStateChange/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceStateChange - [builtin]

### Synopsis

Raised when a presence state changes

### Since

13.0.0

### Description

This differs from the 'PresenceStatus' event because this event is raised for all presence state changes, not only for changes that affect dialplan hints.

### Syntax

```
Event: PresenceStateChange
Presentity: <value>
Status: <value>
Subtype: <value>
Message: <value>
```

##### Arguments

- `Presentity` - The entity whose presence state has changed
- `Status` - The new status of the presentity
- `Subtype` - The new subtype of the presentity
- `Message` - The new message of the presentity

### Class

CALL

### See Also

- [AMI Events PresenceStatus](/Asterisk_22_Documentation/API_Documentation/AMI_Events/PresenceStatus)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
