---
title: CALENDAR_EVENT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_EVENT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CALENDAR\_EVENT()

### Synopsis

Get calendar event notification data from a notification call.

### Since

1.8.0

### Description

Whenever a calendar event notification call is made, the event data may be accessed with this function.

### Syntax

```
CALENDAR_EVENT(field)
```

##### Arguments

- `field`

  - `summary` - The VEVENT SUMMARY property or Exchange event 'subject'
  - `description` - The text description of the event
  - `organizer` - The organizer of the event
  - `location` - The location of the event
  - `categories` - The categories of the event
  - `priority` - The priority of the event
  - `calendar` - The name of the calendar associated with the event
  - `uid` - The unique identifier for this event
  - `start` - The start time of the event
  - `end` - The end time of the event
  - `busystate` - The busy state of the event 0=FREE, 1=TENTATIVE, 2=BUSY

### See Also

- [Dialplan Functions CALENDAR\_BUSY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_BUSY)
- [Dialplan Functions CALENDAR\_QUERY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY)
- [Dialplan Functions CALENDAR\_QUERY\_RESULT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY_RESULT)
- [Dialplan Functions CALENDAR\_WRITE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_WRITE)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
