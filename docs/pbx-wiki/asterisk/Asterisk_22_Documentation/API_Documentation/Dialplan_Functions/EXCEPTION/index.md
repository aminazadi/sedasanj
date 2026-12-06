---
title: EXCEPTION() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/EXCEPTION/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EXCEPTION() - [builtin]

### Synopsis

Retrieve the details of the current dialplan exception.

### Since

1.6.0

### Description

Retrieve the details (specified *field*) of the current dialplan exception.

### Syntax

```
EXCEPTION(field)
```

##### Arguments

- `field` - The following fields are available for retrieval:

  - `reason` - INVALID, ERROR, RESPONSETIMEOUT, ABSOLUTETIMEOUT, or custom value set by the RaiseException() application
  - `context` - The context executing when the exception occurred.
  - `exten` - The extension executing when the exception occurred.
  - `priority` - The numeric priority executing when the exception occurred.

### See Also

- [Dialplan Applications RaiseException](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/RaiseException)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
