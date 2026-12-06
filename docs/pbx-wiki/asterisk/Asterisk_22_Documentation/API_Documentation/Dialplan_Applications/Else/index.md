---
title: Else() - [app_if]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Else/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Else() - [app\_if]

### Synopsis

Define an optional else branch.

### Since

18.16.0, 20.1.0

### Description

Start an Else branch. Execution will jump here if all previous If and ElseIf branches evaluated to false.

### Syntax

```
Else(expr)
```

##### Arguments

- `expr`

### See Also

- [Dialplan Applications If](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/If)
- [Dialplan Applications ElseIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ElseIf)
- [Dialplan Applications EndIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
