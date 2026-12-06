---
title: FAXSessionsComplete¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Events/FAXSessionsComplete/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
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

This documentation was generated from Asterisk branch 21 using version GIT
