---
title: SPEECH() - [app_speech_utils]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/SPEECH/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SPEECH() - [app\_speech\_utils]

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

This documentation was generated from Asterisk branch 23 using version GIT
