---
title: SPEECH()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/SPEECH/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SPEECH()

### Synopsis

Gets information about speech recognition results.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
