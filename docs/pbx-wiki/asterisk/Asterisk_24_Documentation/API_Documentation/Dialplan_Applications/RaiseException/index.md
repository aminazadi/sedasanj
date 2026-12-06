---
title: RaiseException() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/RaiseException/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RaiseException() - [builtin]

### Synopsis

Handle an exceptional condition.

### Since

13.8.0

### Description

This application will jump to the 'e' extension in the current context, setting the dialplan function EXCEPTION(). If the 'e' extension does not exist, the call will hangup.

### Syntax

```
RaiseException(reason)
```

##### Arguments

- `reason`

### See Also

- [Dialplan Functions EXCEPTION](/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/EXCEPTION)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
