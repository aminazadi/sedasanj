---
title: SPEECH()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SPEECH/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SPEECH()

### Synopsis

Gets information about speech recognition results.

### Since

1.6.1.0

### Description

Gets information about speech recognition results.

### Syntax

```
SPEECH(argument)
```

##### Arguments

- `argument`

  - `status` - Returns '1' upon speech object existing, or '0' if not
  - `spoke` - Returns '1' if spoker spoke, or '0' if not
  - `results` - Returns number of results that were recognized.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
