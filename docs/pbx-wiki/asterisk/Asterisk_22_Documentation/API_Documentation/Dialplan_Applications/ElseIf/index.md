---
title: ElseIf() - [app_if]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ElseIf/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ElseIf() - [app\_if]

### Synopsis

Start an else if branch.

### Since

18.16.0, 20.1.0

### Description

Start an optional ElseIf branch. Execution will continue inside the branch if expr is true and if previous If and ElseIf branches evaluated to false.

Please note that execution inside a true If branch will fallthrough into ElseIf unless the If segment is terminated with an ExitIf call. This is only necessary with ElseIf but not with Else.

### Syntax

```
ElseIf(expr)
```

##### Arguments

- `expr`

### See Also

- [Dialplan Applications If](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/If)
- [Dialplan Applications Else](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Else)
- [Dialplan Applications EndIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
