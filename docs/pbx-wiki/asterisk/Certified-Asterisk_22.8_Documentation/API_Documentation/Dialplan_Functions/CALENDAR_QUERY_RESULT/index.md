---
title: CALENDAR_QUERY_RESULT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY_RESULT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CALENDAR\_QUERY\_RESULT()

### Synopsis

Retrieve data from a previously run CALENDAR\_QUERY() call

### Since

1.8.0

### Description

After running CALENDAR\_QUERY and getting a result *id*, calling 'CALENDAR\_QUERY' with that *id* and a *field* will return the data for that field. If multiple events matched the query, and *entry* is provided, information from that event will be returned.

### Syntax

```
CALENDAR_QUERY_RESULT(id,field[,entry])
```

##### Arguments

- `id` - The query ID returned by 'CALENDAR\_QUERY'
- `field`

  - `getnum` - number of events occurring during time range
  - `summary` - A summary of the event
  - `description` - The full event description
  - `organizer` - The event organizer
  - `location` - The event location
  - `categories` - The categories of the event
  - `priority` - The priority of the event
  - `calendar` - The name of the calendar associted with the event
  - `uid` - The unique identifier for the event
  - `start` - The start time of the event (in seconds since epoch)
  - `end` - The end time of the event (in seconds since epoch)
  - `busystate` - The busy status of the event 0=FREE, 1=TENTATIVE, 2=BUSY
- `entry` - Return data from a specific event returned by the query

### See Also

- [Dialplan Functions CALENDAR\_BUSY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_BUSY)
- [Dialplan Functions CALENDAR\_EVENT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_EVENT)
- [Dialplan Functions CALENDAR\_QUERY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY)
- [Dialplan Functions CALENDAR\_WRITE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_WRITE)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
