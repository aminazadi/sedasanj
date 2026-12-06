---
title: HINT()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/HINT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HINT()

### Synopsis

Get the devices set for a dialplan hint.

### Since

1.6.0

### Description

The HINT function can be used to retrieve the list of devices that are mapped to a dialplan hint.

Example: Hint for extension 1234

```
same => n,NoOp(Hint for Extension 1234 is ${HINT(1234)})
```

### Syntax

```
HINT(extension,options)
```

##### Arguments

- `extension`

  - `extension` **required**
  - `context`
- `options`

  - `n` - Retrieve name on the hint instead of list of devices.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
