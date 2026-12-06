---
title: If() - [app_if]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/If/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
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

- [Dialplan Applications ElseIf](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/ElseIf)
- [Dialplan Applications Else](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/Else)
- [Dialplan Applications EndIf](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Asterisk_24_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
