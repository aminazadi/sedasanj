---
title: CoreShowChannelsComplete¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/CoreShowChannelsComplete/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CoreShowChannelsComplete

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

- [AMI Actions CoreShowChannels](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/CoreShowChannels)
- [AMI Events CoreShowChannel](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/CoreShowChannel)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
