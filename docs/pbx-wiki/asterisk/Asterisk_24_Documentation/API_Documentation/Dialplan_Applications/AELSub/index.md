---
title: AELSub() - [pbx_ael]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/AELSub/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AELSub() - [pbx\_ael]

### Synopsis

Launch subroutine built with AEL

### Since

10.0.0

### Description

Execute the named subroutine, defined in AEL, from another dialplan language, such as extensions.conf, Realtime extensions, or Lua.

The purpose of this application is to provide a sane entry point into AEL subroutines, the implementation of which may change from time to time.

### Syntax

```
AELSub(routine,[args])
```

##### Arguments

- `routine` - Named subroutine to execute.
- `args`

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
