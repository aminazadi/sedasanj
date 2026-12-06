---
title: PresenceState¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PresenceState/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceState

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

- [AMI Events PresenceStatus](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/PresenceStatus)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
