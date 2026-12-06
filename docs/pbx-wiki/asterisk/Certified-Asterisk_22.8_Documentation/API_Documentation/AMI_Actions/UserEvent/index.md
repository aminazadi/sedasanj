---
title: UserEvent¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/UserEvent/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# UserEvent

### Synopsis

Send an arbitrary event.

### Since

1.4.0

### Description

Send an event to manager sessions.

### Syntax

```
Action: UserEvent
ActionID: <value>
UserEvent: <value>
Header1: <value>
HeaderN: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `UserEvent` - Event string to send.
- `Header1` - Content1.
- `HeaderN` - ContentN.

### See Also

- [AMI Events UserEvent](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/UserEvent)
- [Dialplan Applications UserEvent](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/UserEvent)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
