---
title: DeviceStateListComplete - [res_manager_devicestate]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Events/DeviceStateListComplete/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# DeviceStateListComplete - [res\_manager\_devicestate]

### Synopsis

Indicates the end of the list the current known extension states.

### Since

13.0.0

### Syntax

```
Event: DeviceStateListComplete
EventList: <value>
ListItems: <value>
```

##### Arguments

- `EventList` - Conveys the status of the event list.
- `ListItems` - Conveys the number of statuses reported.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
