---
title: REALTIME_FIELD()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_FIELD/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REALTIME\_FIELD()

### Synopsis

RealTime query function.

### Since

1.6.2.0

### Description

This function retrieves a single item, *fieldname* from the RT engine, where *fieldmatch* contains the value *matchvalue*. When written to, the REALTIME\_FIELD() function performs identically to the REALTIME() function.

### Syntax

```
REALTIME_FIELD(family,fieldmatch,matchvalue,fieldname)
```

##### Arguments

- `family`
- `fieldmatch`
- `matchvalue`
- `fieldname`

### See Also

- [Dialplan Functions REALTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME)
- [Dialplan Functions REALTIME\_STORE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_STORE)
- [Dialplan Functions REALTIME\_DESTROY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_DESTROY)
- [Dialplan Functions REALTIME\_HASH](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_HASH)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
