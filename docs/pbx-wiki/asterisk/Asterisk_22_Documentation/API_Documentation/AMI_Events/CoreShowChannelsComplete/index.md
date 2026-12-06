---
title: CoreShowChannelsComplete - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Events/CoreShowChannelsComplete/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CoreShowChannelsComplete - [builtin]

### Synopsis

Raised at the end of the CoreShowChannel list produced by the CoreShowChannels command.

### Since

18.26.0, 20.11.0, 21.6.0, 22.1.0

### Syntax

```
Event: CoreShowChannelsComplete
ActionID: <value>
EventList: <value>
ListItems: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `EventList` - Conveys the status of the command response list
- `ListItems` - The total number of list items produced

### Class

CALL

### See Also

- [AMI Actions CoreShowChannels](/Asterisk_22_Documentation/API_Documentation/AMI_Actions/CoreShowChannels)
- [AMI Events CoreShowChannel](/Asterisk_22_Documentation/API_Documentation/AMI_Events/CoreShowChannel)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
