---
title: PresenceStateList¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PresenceStateList/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceStateList

### Synopsis

List the current known presence states.

### Since

13.0.0

### Description

This will list out all known presence states in a sequence of *PresenceStateChange* events. When finished, a *PresenceStateListComplete* event will be emitted.

### Syntax

```
Action: PresenceStateList
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### See Also

- [AMI Actions PresenceState](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/PresenceState)
- [AMI Events PresenceStatus](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/PresenceStatus)
- [Dialplan Functions PRESENCE\_STATE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/PRESENCE_STATE)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
