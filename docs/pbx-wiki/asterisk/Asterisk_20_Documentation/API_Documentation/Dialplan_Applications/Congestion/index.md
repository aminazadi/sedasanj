---
title: Congestion() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Congestion/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Congestion() - [builtin]

### Synopsis

Indicate the Congestion condition.

### Since

13.8.0

### Description

This application will indicate the congestion condition to the calling channel.

### Syntax

```
Congestion([timeout])
```

##### Arguments

- `timeout` - If specified, the calling channel will be hung up after the specified number of seconds. Otherwise, this application will wait until the calling channel hangs up.

### See Also

- [Dialplan Applications Busy](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Busy)
- [Dialplan Applications Progress](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Progress)
- [Dialplan Applications PlayTones](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/PlayTones)
- [Dialplan Applications Hangup](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Hangup)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
