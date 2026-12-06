---
title: PresenceStateList - [res_manager_presencestate]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/PresenceStateList/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PresenceStateList - [res\_manager\_presencestate]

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

- [AMI Actions PresenceState](/Asterisk_24_Documentation/API_Documentation/AMI_Actions/PresenceState)
- [AMI Events PresenceStatus](/Asterisk_24_Documentation/API_Documentation/AMI_Events/PresenceStatus)
- [Dialplan Functions PRESENCE\_STATE](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/PRESENCE_STATE)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
