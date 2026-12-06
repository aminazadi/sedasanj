---
title: MacroExit()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MacroExit/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MacroExit()

### Synopsis

Exit from Macro.

### Description

Causes the currently running macro to exit as if it had ended normally by running out of priorities to execute. If used outside a macro, will likely cause unexpected behavior.

### Syntax

```
MacroExit()
```

##### Arguments

### See Also

- [Dialplan Applications Macro](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Macro)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
