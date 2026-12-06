---
title: GOSUB¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AGI_Commands/gosub/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GOSUB

### Synopsis

Cause the channel to execute the specified dialplan subroutine.

### Description

Cause the channel to execute the specified dialplan subroutine, returning to the dialplan with execution of a Return().

### Syntax

```
GOSUB CONTEXT EXTENSION PRIORITY OPTIONAL-ARGUMENT
```

##### Arguments

- `context`
- `extension`
- `priority`
- `optional-argument`

### See Also

- [Dialplan Applications Gosub](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Gosub)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
