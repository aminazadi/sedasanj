---
title: Hangup()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Hangup/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Hangup()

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

- [Dialplan Applications Answer](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Answer)
- [Dialplan Applications Busy](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Busy)
- [Dialplan Applications Congestion](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Congestion)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
