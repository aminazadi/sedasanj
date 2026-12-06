---
title: Return() - [app_stack]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Return/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Return() - [app\_stack]

### Synopsis

Return from gosub routine.

### Since

1.2.0

### Description

Jumps to the last label on the stack, removing it. The return *value*, if any, is saved in the channel variable **GOSUB\_RETVAL**.

### Syntax

```
Return([value])
```

##### Arguments

- `value` - Return value.

### See Also

- [Dialplan Applications Gosub](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications StackPop](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/StackPop)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
