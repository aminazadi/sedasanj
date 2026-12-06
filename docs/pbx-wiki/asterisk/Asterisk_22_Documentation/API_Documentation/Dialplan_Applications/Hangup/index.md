---
title: Hangup() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Hangup/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Hangup() - [builtin]

### Synopsis

Hang up the calling channel.

### Since

13.8.0

### Description

This application will hang up the calling channel.

### Syntax

```
Hangup([causecode])
```

##### Arguments

- `causecode` - If a *causecode* is given the channel's hangup cause will be set to the given value.

### See Also

- [Dialplan Applications Answer](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Answer)
- [Dialplan Applications Busy](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Busy)
- [Dialplan Applications Congestion](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Congestion)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
