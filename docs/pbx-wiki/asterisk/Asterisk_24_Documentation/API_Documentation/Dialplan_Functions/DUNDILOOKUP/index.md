---
title: DUNDILOOKUP() - [pbx_dundi]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/DUNDILOOKUP/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DUNDILOOKUP() - [pbx\_dundi]

### Synopsis

Do a DUNDi lookup of a phone number.

### Since

1.8.0

### Description

This will do a DUNDi lookup of the given phone number.

This function will return the Technology/Resource found in the first result in the DUNDi lookup. If no results were found, the result will be blank.

### Syntax

```
DUNDILOOKUP(number,context,options)
```

##### Arguments

- `number`
- `context` - If not specified the default will be 'e164'.
- `options`

  - `b` - Bypass the internal DUNDi cache

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
