---
title: TESTTIME()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TESTTIME/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TESTTIME()

### Synopsis

Sets a time to be used with the channel to test logical conditions.

### Since

1.8.0

### Description

To test dialplan timing conditions at times other than the current time, use this function to set an alternate date and time. For example, you may wish to evaluate whether a location will correctly identify to callers that the area is closed on Christmas Day, when Christmas would otherwise fall on a day when the office is normally open.

### Syntax

```
TESTTIME(date,time[,zone])
```

##### Arguments

- `date` - Date in ISO 8601 format
- `time` - Time in HH:MM:SS format (24-hour time)
- `zone` - Timezone name

### See Also

- [Dialplan Applications GotoIfTime](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/GotoIfTime)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
