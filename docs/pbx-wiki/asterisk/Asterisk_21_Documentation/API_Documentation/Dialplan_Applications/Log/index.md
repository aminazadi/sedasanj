---
title: Log()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Log/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Log()

### Synopsis

Send arbitrary text to a selected log level.

### Since

1.4.0

### Description

Sends an arbitrary text message to a selected log level.

### Syntax

```
Log(level,message)
```

##### Arguments

- `level` - Level must be one of 'ERROR', 'WARNING', 'NOTICE', 'DEBUG', 'VERBOSE', 'DTMF', or the name of a custom dynamic logging level.
- `message` - Output text message.

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
