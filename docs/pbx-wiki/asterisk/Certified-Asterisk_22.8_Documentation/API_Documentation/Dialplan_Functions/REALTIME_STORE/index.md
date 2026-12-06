---
title: REALTIME_STORE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_STORE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REALTIME\_STORE()

### Synopsis

RealTime Store Function.

### Since

1.6.0

### Description

This function will insert a new set of values into the RealTime repository. If RT engine provides an unique ID of the stored record, REALTIME\_STORE(...)=.. creates channel variable named RTSTOREID, which contains value of unique ID. Currently, a maximum of 30 field/value pairs is supported.

### Syntax

```
REALTIME_STORE(family,field1,fieldN[,...],field30)
```

##### Arguments

- `family`
- `field1`
- `fieldN`
- `field30`

### See Also

- [Dialplan Functions REALTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME)
- [Dialplan Functions REALTIME\_DESTROY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_DESTROY)
- [Dialplan Functions REALTIME\_FIELD](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_FIELD)
- [Dialplan Functions REALTIME\_HASH](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_HASH)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
