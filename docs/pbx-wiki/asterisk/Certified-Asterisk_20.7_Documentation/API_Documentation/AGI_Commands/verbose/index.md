---
title: VERBOSE¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AGI_Commands/verbose/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VERBOSE

### Synopsis

Logs a message to the asterisk verbose log.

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

- [Dialplan Applications AGI](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
