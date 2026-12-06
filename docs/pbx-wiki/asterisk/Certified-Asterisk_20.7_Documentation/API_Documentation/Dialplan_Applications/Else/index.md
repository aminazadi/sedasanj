---
title: Else()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Else/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Else()

### Synopsis

Define an optional else branch.

### Description

Start an Else branch. Execution will jump here if all previous If and ElseIf branches evaluated to false.

### Syntax

```
Else(expr)
```

##### Arguments

- `expr`

### See Also

- [Dialplan Applications If](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/If)
- [Dialplan Applications ElseIf](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ElseIf)
- [Dialplan Applications EndIf](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/EndIf)
- [Dialplan Applications ExitIf](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/ExitIf)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
