---
title: If()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/If/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# If()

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

- [Dialplan Applications ElseIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ElseIf)
- [Dialplan Applications Else](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Else)
- [Dialplan Applications EndIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
