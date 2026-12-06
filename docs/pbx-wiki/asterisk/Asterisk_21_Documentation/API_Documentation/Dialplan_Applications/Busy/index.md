---
title: Busy()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Busy/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Busy()

### Synopsis

Indicate the Busy condition.

### Since

13.8.0

### Description

This application will indicate the busy condition to the calling channel.

### Syntax

```
Busy([timeout])
```

##### Arguments

- `timeout` - If specified, the calling channel will be hung up after the specified number of seconds. Otherwise, this application will wait until the calling channel hangs up.

### See Also

- [Dialplan Applications Congestion](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Congestion)
- [Dialplan Applications Progress](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Progress)
- [Dialplan Applications PlayTones](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/PlayTones)
- [Dialplan Applications Hangup](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Hangup)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
