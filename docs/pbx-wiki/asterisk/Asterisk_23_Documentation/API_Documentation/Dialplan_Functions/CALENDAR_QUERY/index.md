---
title: CALENDAR_QUERY() - [res_calendar]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CALENDAR\_QUERY() - [res\_calendar]

### Synopsis

Query a calendar server and store the data on a channel

### Since

1.8.0

### Description

Get a list of events in the currently accessible timeframe of the *calendar* The function returns the id for accessing the result with CALENDAR\_QUERY\_RESULT()

### Syntax

```
CALENDAR_QUERY(calendar[,start[,end]])
```

##### Arguments

- `calendar` - The calendar that should be queried
- `start` - The start time of the query (in seconds since epoch)
- `end` - The end time of the query (in seconds since epoch)

### See Also

- [Dialplan Functions CALENDAR\_BUSY](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_BUSY)
- [Dialplan Functions CALENDAR\_EVENT](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_EVENT)
- [Dialplan Functions CALENDAR\_QUERY\_RESULT](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY_RESULT)
- [Dialplan Functions CALENDAR\_WRITE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_WRITE)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
