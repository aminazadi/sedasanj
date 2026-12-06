---
title: NoOp() - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/NoOp/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# NoOp() - [builtin]

### Synopsis

Do Nothing (No Operation).

### Since

13.8.0

### Description

This application does nothing. However, it is useful for debugging purposes.

This method can be used to see the evaluations of variables or functions without having any effect.

### Syntax

```
NoOp([text])
```

##### Arguments

- `text` - Any text provided can be viewed at the Asterisk CLI.

### See Also

- [Dialplan Applications Verbose](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Verbose)
- [Dialplan Applications Log](/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Log)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
