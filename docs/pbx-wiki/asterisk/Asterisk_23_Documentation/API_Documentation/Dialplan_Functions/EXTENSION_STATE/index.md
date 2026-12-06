---
title: EXTENSION_STATE() - [func_extstate]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/EXTENSION_STATE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EXTENSION\_STATE() - [func\_extstate]

### Synopsis

Get an extension's state.

### Since

1.6.0

### Description

The EXTENSION\_STATE function can be used to retrieve the state from any hinted extension. For example:

NoOp(1234@default has state ${EXTENSION\_STATE(1234)})

NoOp(4567@home has state ${EXTENSION\_STATE(4567@home)})

The possible values returned by this function are:

UNKNOWN | NOT\_INUSE | INUSE | BUSY | INVALID | UNAVAILABLE | RINGING | RINGINUSE | HOLDINUSE | ONHOLD

### Syntax

```
EXTENSION_STATE(extension@context)
```

##### Arguments

- `extension`
- `context` - If it is not specified defaults to 'default'.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
