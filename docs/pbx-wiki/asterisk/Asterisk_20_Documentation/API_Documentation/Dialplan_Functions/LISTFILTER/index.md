---
title: LISTFILTER() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/LISTFILTER/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# LISTFILTER() - [func\_strings]

### Synopsis

Remove an item from a list, by name.

### Since

1.6.2.0

### Description

Remove *value* from the list contained in the *varname* variable, where the list delimiter is specified by the *delim* parameter. This is very useful for removing a single channel name from a list of channels, for example.

### Syntax

```
LISTFILTER(varname,delim,value)
```

##### Arguments

- `varname`
- `delim`
- `value`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
