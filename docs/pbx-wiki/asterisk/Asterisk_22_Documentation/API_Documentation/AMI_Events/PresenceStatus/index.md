---
title: PresenceStatus - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/PresenceStatus/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceStatus - [builtin]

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

- [AMI Actions PresenceState](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/PresenceState)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
