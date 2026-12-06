---
title: Else()¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/Else/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Else()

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

- [Dialplan Applications If](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/If)
- [Dialplan Applications ElseIf](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/ElseIf)
- [Dialplan Applications EndIf](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Asterisk_21_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
