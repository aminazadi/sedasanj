---
title: MEETME_INFO() - [app_meetme]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/MEETME_INFO/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MEETME\_INFO() - [app\_meetme]

### Synopsis

Query a given conference of various properties.

### Since

1.6.1.0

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

- [Dialplan Applications MeetMe](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/MeetMe)
- [Dialplan Applications MeetMeCount](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/MeetMeCount)
- [Dialplan Applications MeetMeAdmin](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/MeetMeAdmin)
- [Dialplan Applications MeetMeChannelAdmin](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/MeetMeChannelAdmin)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
