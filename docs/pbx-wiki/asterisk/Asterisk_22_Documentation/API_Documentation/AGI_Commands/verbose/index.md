---
title: VERBOSE¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AGI_Commands/verbose/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VERBOSE

### Synopsis

Logs a message to the asterisk verbose log.

### Since

0.4.0

### Description

Sends *message* to the console via verbose message system. *level* is the verbose level (1-4). Always returns '1'

### Syntax

```
VERBOSE MESSAGE LEVEL
```

##### Arguments

- `message`
- `level`

### See Also

- [Dialplan Applications AGI](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
