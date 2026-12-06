---
title: While() - [app_while]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/While/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# While() - [app\_while]

### Synopsis

Start a while loop.

### Since

1.2.0

### Description

Start a While Loop. Execution will return to this point when 'EndWhile()' is called until expr is no longer true.

### Syntax

```
While(expr)
```

##### Arguments

- `expr`

### See Also

- [Dialplan Applications EndWhile](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/EndWhile)
- [Dialplan Applications ExitWhile](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ExitWhile)
- [Dialplan Applications ContinueWhile](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/ContinueWhile)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
