---
title: PresenceStatus¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/PresenceStatus/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceStatus

### Synopsis

Raised when a hint changes due to a presence state change.

### Since

18.26.0, 20.11.0, 21.6.0, 22.1.0

### Syntax

```
Event: PresenceStatus
Exten: <value>
Context: <value>
Hint: <value>
Status: <value>
Subtype: <value>
Message: <value>
```

##### Arguments

- `Exten`
- `Context`
- `Hint`
- `Status`
- `Subtype`
- `Message`

### Class

CALL

### See Also

- [AMI Actions PresenceState](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PresenceState)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
