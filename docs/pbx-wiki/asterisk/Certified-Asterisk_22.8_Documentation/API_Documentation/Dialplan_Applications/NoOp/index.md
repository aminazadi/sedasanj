---
title: NoOp()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/NoOp/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# NoOp()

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

- [Dialplan Applications Verbose](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Verbose)
- [Dialplan Applications Log](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Log)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
