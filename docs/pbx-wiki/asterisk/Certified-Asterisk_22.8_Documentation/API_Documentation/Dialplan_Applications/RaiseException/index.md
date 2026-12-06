---
title: RaiseException()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/RaiseException/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# RaiseException()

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

- [Dialplan Functions EXCEPTION](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/EXCEPTION)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
