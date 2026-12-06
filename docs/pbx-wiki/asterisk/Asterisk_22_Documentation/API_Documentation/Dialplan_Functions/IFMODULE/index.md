---
title: IFMODULE() - [func_module]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/IFMODULE/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IFMODULE() - [func\_module]

### Synopsis

Checks if an Asterisk module is loaded in memory.

### Since

1.6.0

### Description

Checks if a module is loaded. Use the full module name as shown by the list in 'module list'. Returns '1' if module exists in memory, otherwise '0'

### Syntax

```
IFMODULE(modulename.so)
```

##### Arguments

- `modulename.so` - Module name complete with '.so'

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
