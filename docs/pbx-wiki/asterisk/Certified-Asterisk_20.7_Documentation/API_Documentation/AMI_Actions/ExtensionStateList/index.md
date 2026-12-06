---
title: ExtensionStateList¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ExtensionStateList/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExtensionStateList

### Synopsis

List the current known extension states.

### Since

13.0.0

### Description

This will list out all known extension states in a sequence of *ExtensionStatus* events. When finished, a *ExtensionStateListComplete* event will be emitted.

### Syntax

```
Action: ExtensionStateList
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### See Also

- [AMI Actions ExtensionState](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ExtensionState)
- [Dialplan Functions HINT](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/HINT)
- [Dialplan Functions EXTENSION\_STATE](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/EXTENSION_STATE)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
