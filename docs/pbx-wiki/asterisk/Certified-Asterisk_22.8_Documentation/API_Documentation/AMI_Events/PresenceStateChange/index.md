---
title: PresenceStateChange¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/PresenceStateChange/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceStateChange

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

- [AMI Events PresenceStatus](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/PresenceStatus)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
