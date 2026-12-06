---
title: Return()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Return/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Return()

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

- [Dialplan Applications Gosub](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications StackPop](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/StackPop)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
