---
title: CONNECTEDLINE() - [func_callerid]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/CONNECTEDLINE/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CONNECTEDLINE() - [func\_callerid]

### Synopsis

Gets or sets Connected Line data on the channel.

### Since

1.8.0

### Description

Gets or sets Connected Line data on the channel.

The *pres* field gets/sets a combined value for *name-pres* and *num-pres*.

The allowable values for the *name-charset* field are the following:

- `unknown` - Unknown
- `iso8859-1` - ISO8859-1
- `withdrawn` - Withdrawn
- `iso8859-2` - ISO8859-2
- `iso8859-3` - ISO8859-3
- `iso8859-4` - ISO8859-4
- `iso8859-5` - ISO8859-5
- `iso8859-7` - ISO8859-7
- `bmp` - ISO10646 Bmp String
- `utf8` - ISO10646 UTF-8 String  
   The allowable values for the *num-pres*, *name-pres*, and *pres* fields are the following:
- `allowed_not_screened` - Presentation Allowed, Not Screened.
- `allowed_passed_screen` - Presentation Allowed, Passed Screen.
- `allowed_failed_screen` - Presentation Allowed, Failed Screen.
- `allowed` - Presentation Allowed, Network Number.
- `prohib_not_screened` - Presentation Prohibited, Not Screened.
- `prohib_passed_screen` - Presentation Prohibited, Passed Screen.
- `prohib_failed_screen` - Presentation Prohibited, Failed Screen.
- `prohib` - Presentation Prohibited, Network Number.
- `unavailable` - Number Unavailable.

### Syntax

```
CONNECTEDLINE(datatype,i)
```

##### Arguments

- `datatype` - The allowable datatypes are:

  - `all`
  - `name`
  - `name-valid`
  - `name-charset`
  - `name-pres`
  - `num`
  - `num-valid`
  - `num-plan`
  - `num-pres`
  - `pres`
  - `subaddr`
  - `subaddr-valid`
  - `subaddr-type`
  - `subaddr-odd`
  - `tag`
  - `priv-all`
  - `priv-name`
  - `priv-name-valid`
  - `priv-name-charset`
  - `priv-name-pres`
  - `priv-num`
  - `priv-num-valid`
  - `priv-num-plan`
  - `priv-num-pres`
  - `priv-subaddr`
  - `priv-subaddr-valid`
  - `priv-subaddr-type`
  - `priv-subaddr-odd`
  - `priv-tag`
- `i` - If set, this will prevent the channel from sending out protocol messages because of the value being set

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
