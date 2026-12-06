---
title: REALTIME_FIELD() - [func_realtime]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_FIELD/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REALTIME\_FIELD() - [func\_realtime]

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

- [Dialplan Functions REALTIME](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME)
- [Dialplan Functions REALTIME\_STORE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_STORE)
- [Dialplan Functions REALTIME\_DESTROY](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_DESTROY)
- [Dialplan Functions REALTIME\_HASH](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_HASH)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
