---
title: MEETME_INFO()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/MEETME_INFO/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MEETME\_INFO()

### Synopsis

Query a given conference of various properties.

### Description

### Syntax

```
MEETME_INFO(keyword,confno)
```

##### Arguments

- `keyword` - Options:

  - `lock` - Boolean of whether the corresponding conference is locked.
  - `parties` - Number of parties in a given conference
  - `activity` - Duration of conference in seconds.
  - `dynamic` - Boolean of whether the corresponding conference is dynamic.
- `confno` - Conference number to retrieve information from.

### See Also

- [Dialplan Applications MeetMe](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMe)
- [Dialplan Applications MeetMeCount](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMeCount)
- [Dialplan Applications MeetMeAdmin](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMeAdmin)
- [Dialplan Applications MeetMeChannelAdmin](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MeetMeChannelAdmin)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
