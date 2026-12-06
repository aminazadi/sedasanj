---
title: AELSub()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AELSub/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AELSub()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
