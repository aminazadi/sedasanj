---
title: FAXSessionsComplete - [res_fax]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/FAXSessionsComplete/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FAXSessionsComplete - [res\_fax]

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

This documentation was generated from Asterisk branch 23 using version GIT
