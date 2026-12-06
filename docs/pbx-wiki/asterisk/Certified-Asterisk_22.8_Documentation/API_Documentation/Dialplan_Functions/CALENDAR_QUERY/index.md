---
title: CALENDAR_QUERY()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CALENDAR\_QUERY()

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

- [Dialplan Functions CALENDAR\_BUSY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_BUSY)
- [Dialplan Functions CALENDAR\_EVENT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_EVENT)
- [Dialplan Functions CALENDAR\_QUERY\_RESULT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_QUERY_RESULT)
- [Dialplan Functions CALENDAR\_WRITE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/CALENDAR_WRITE)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
