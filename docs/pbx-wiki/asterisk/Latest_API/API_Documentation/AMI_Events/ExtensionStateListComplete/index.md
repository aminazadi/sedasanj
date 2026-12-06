---
title: ExtensionStateListComplete - [builtin]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/ExtensionStateListComplete/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExtensionStateListComplete - [builtin]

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

This documentation was generated from Asterisk branch 23 using version GIT
