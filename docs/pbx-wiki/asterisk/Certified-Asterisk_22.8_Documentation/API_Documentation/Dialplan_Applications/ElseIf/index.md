---
title: ElseIf()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ElseIf/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ElseIf()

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

- [Dialplan Applications If](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/If)
- [Dialplan Applications Else](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Else)
- [Dialplan Applications EndIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
