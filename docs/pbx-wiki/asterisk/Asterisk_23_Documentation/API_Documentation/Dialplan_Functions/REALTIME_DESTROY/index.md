---
title: REALTIME_DESTROY() - [func_realtime]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_DESTROY/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REALTIME\_DESTROY() - [func\_realtime]

### Synopsis

RealTime Destroy Function.

### Since

1.6.0

### Description

This function acts in the same way as REALTIME(....) does, except that it destroys the matched record in the RT engine.

Note

If 'live\_dangerously' in 'asterisk.conf' is set to 'no', this function can only be read from the dialplan, and not directly from external protocols. It can, however, be executed as a write operation ('REALTIME\_DESTROY(family, fieldmatch)=ignored')

### Syntax

```
REALTIME_DESTROY(family,fieldmatch,matchvalue,delim1,delim2)
```

##### Arguments

- `family`
- `fieldmatch`
- `matchvalue`
- `delim1`
- `delim2`

### See Also

- [Dialplan Functions REALTIME](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME)
- [Dialplan Functions REALTIME\_STORE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_STORE)
- [Dialplan Functions REALTIME\_FIELD](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_FIELD)
- [Dialplan Functions REALTIME\_HASH](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/REALTIME_HASH)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
