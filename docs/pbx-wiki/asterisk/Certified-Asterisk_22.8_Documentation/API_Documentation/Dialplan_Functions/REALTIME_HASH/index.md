---
title: REALTIME_HASH()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_HASH/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REALTIME\_HASH()

### Synopsis

RealTime query function.

### Since

1.6.2.0

### Description

This function retrieves a single record from the RT engine, where *fieldmatch* contains the value *matchvalue* and formats the output suitably, such that it can be assigned to the HASH() function. The HASH() function then provides a suitable method for retrieving each field value of the record.

### Syntax

```
REALTIME_HASH(family,fieldmatch,matchvalue)
```

##### Arguments

- `family`
- `fieldmatch`
- `matchvalue`

### See Also

- [Dialplan Functions REALTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME)
- [Dialplan Functions REALTIME\_STORE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_STORE)
- [Dialplan Functions REALTIME\_DESTROY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_DESTROY)
- [Dialplan Functions REALTIME\_FIELD](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_FIELD)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
