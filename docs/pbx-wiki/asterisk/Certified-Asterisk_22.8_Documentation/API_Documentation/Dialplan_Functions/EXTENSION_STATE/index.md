---
title: EXTENSION_STATE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/EXTENSION_STATE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EXTENSION\_STATE()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
