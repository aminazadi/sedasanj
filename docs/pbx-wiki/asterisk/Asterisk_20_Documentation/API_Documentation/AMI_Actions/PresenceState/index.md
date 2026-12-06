---
title: PresenceState - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PresenceState/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# PresenceState - [builtin]

### Synopsis

Check Presence State

### Since

11.0.0

### Description

Report the presence state for the given presence provider.

Will return a 'Presence State' message. The response will include the presence state and, if set, a presence subtype and custom message.

### Syntax

```
Action: PresenceState
ActionID: <value>
Provider: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Provider` - Presence Provider to check the state of

### See Also

- [AMI Events PresenceStatus](/Asterisk_20_Documentation/API_Documentation/AMI_Events/PresenceStatus)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
