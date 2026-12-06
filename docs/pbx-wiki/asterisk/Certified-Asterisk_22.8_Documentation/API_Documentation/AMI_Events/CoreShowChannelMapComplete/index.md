---
title: CoreShowChannelMapComplete¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/CoreShowChannelMapComplete/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CoreShowChannelMapComplete

### Synopsis

Raised at the end of the CoreShowChannelMap list produced by the CoreShowChannelMap command.

### Since

18.26.0, 20.11.0, 21.6.0, 22.1.0

### Syntax

```
Event: CoreShowChannelMapComplete
EventList: <value>
ListItems: <value>
```

##### Arguments

- `EventList` - Conveys the status of the command response list
- `ListItems` - The total number of list items produced

### Class

CALL

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
