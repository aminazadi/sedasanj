---
title: REALTIME()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REALTIME()

### Synopsis

RealTime Read/Write Functions.

### Since

1.4.0

### Description

This function will read or write values from/to a RealTime repository. REALTIME(....) will read names/values from the repository, and REALTIME(....)= will write a new value/field to the repository. On a read, this function returns a delimited text string. The name/value pairs are delimited by *delim1*, and the name and value are delimited between each other with delim2. If there is no match, NULL will be returned by the function. On a write, this function will always return NULL.

### Syntax

```
REALTIME(family,fieldmatch,matchvalue,delim1|field,delim2)
```

##### Arguments

- `family`
- `fieldmatch`
- `matchvalue`
- `delim1|field` - Use *delim1* with *delim2* on read and *field* without *delim2* on write  
   If we are reading and *delim1* is not specified, defaults to ','
- `delim2` - Parameter only used when reading, if not specified defaults to '='

### See Also

- [Dialplan Functions REALTIME\_STORE](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_STORE)
- [Dialplan Functions REALTIME\_DESTROY](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_DESTROY)
- [Dialplan Functions REALTIME\_FIELD](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_FIELD)
- [Dialplan Functions REALTIME\_HASH](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/REALTIME_HASH)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
