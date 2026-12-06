---
title: CALENDAR_WRITE() - [res_calendar]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_WRITE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CALENDAR\_WRITE() - [res\_calendar]

### Synopsis

Write an event to a calendar

### Since

1.8.0

### Description

Example: Set calendar fields

```
same => n,Set(CALENDAR_WRITE(calendar,field1,field2,field3)=val1,val2,val3)
```

The field and value arguments can easily be set/passed using the HASHKEYS() and HASH() functions  

- `CALENDAR_SUCCESS` - The status of the write operation to the calendar

  - `1` - The event was successfully written to the calendar.
  - `0` - The event was not written to the calendar due to network issues, permissions, etc.

### Syntax

```
CALENDAR_WRITE(calendar,field[,...])
```

##### Arguments

- `calendar` - The calendar to write to
- `field`

  - `summary` - A summary of the event
  - `description` - The full event description
  - `organizer` - The event organizer
  - `location` - The event location
  - `categories` - The categories of the event
  - `priority` - The priority of the event
  - `uid` - The unique identifier for the event
  - `start` - The start time of the event (in seconds since epoch)
  - `end` - The end time of the event (in seconds since epoch)
  - `busystate` - The busy status of the event 0=FREE, 1=TENTATIVE, 2=BUSY

### See Also

- [Dialplan Functions CALENDAR\_BUSY](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_BUSY)
- [Dialplan Functions CALENDAR\_EVENT](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_EVENT)
- [Dialplan Functions CALENDAR\_QUERY](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY)
- [Dialplan Functions CALENDAR\_QUERY\_RESULT](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY_RESULT)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
