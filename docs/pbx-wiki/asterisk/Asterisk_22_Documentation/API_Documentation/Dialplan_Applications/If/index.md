---
title: If() - [app_if]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/If/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# If() - [app\_if]

### Synopsis

Start an if branch.

### Since

18.16.0, 20.1.0

### Description

Start an If branch. Execution will continue inside the branch if expr is true.

Note

This application (and related applications) set variables internally during execution.

### Syntax

```
If(expr)
```

##### Arguments

- `expr`

### See Also

- [Dialplan Applications ElseIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ElseIf)
- [Dialplan Applications Else](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Else)
- [Dialplan Applications EndIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
