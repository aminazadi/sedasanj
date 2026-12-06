---
title: STRPTIME() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/STRPTIME/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STRPTIME() - [func\_strings]

### Synopsis

Returns the epoch of the arbitrary date/time string structured as described by the format.

### Since

1.4.0

### Description

This is useful for converting a date into 'EPOCH' time, possibly to pass to an application like SayUnixTime or to calculate the difference between the two date strings

Example: Prints 1141219835

```
same => n,NoOp(${STRPTIME(2006-03-01 07:30:35,America/Chicago,%Y-%m-%d %H:%M:%S)})
```

### Syntax

```
STRPTIME(datetime,timezone,format)
```

##### Arguments

- `datetime`
- `timezone`
- `format`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
