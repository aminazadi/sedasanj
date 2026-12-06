---
title: ExtensionStateListComplete¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Events/ExtensionStateListComplete/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExtensionStateListComplete

### Synopsis

Indicates the end of the list the current known extension states.

### Since

13.0.0

### Syntax

```
Event: ExtensionStateListComplete
EventList: <value>
ListItems: <value>
```

##### Arguments

- `EventList` - Conveys the status of the event list.
- `ListItems` - Conveys the number of statuses reported.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
