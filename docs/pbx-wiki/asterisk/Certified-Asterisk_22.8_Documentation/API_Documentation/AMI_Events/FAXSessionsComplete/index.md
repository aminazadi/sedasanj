---
title: FAXSessionsComplete¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/FAXSessionsComplete/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FAXSessionsComplete

### Synopsis

Raised when all FAXSession events are completed for a FAXSessions command

### Since

13.0.0

### Syntax

```
Event: FAXSessionsComplete
[ActionID: <value>]
Total: <value>
```

##### Arguments

- `ActionID`
- `Total` - Count of FAXSession events sent in response to FAXSessions action

### Class

CALL

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
