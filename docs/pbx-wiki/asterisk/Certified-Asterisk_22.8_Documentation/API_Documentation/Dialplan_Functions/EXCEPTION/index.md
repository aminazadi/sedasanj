---
title: EXCEPTION()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/EXCEPTION/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EXCEPTION()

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

- [Dialplan Applications RaiseException](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/RaiseException)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
