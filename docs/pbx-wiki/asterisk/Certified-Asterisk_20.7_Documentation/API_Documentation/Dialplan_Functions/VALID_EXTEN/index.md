---
title: VALID_EXTEN()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/VALID_EXTEN/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# VALID\_EXTEN()

### Synopsis

Determine whether an extension exists or not.

### Description

Returns a true value if the indicated *context*, *extension*, and *priority* exist.

Warning

This function has been deprecated in favor of the 'DIALPLAN\_EXISTS()' function

### Syntax

```
VALID_EXTEN(context,extension,priority)
```

##### Arguments

- `context` - Defaults to the current context
- `extension`
- `priority` - Priority defaults to '1'.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
