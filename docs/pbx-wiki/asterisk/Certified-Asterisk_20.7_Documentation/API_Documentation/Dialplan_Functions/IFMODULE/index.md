---
title: IFMODULE()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/IFMODULE/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IFMODULE()

### Synopsis

Checks if an Asterisk module is loaded in memory.

### Description

Checks if a module is loaded. Use the full module name as shown by the list in 'module list'. Returns '1' if module exists in memory, otherwise '0'

### Syntax

```
IFMODULE(modulename.so)
```

##### Arguments

- `modulename.so` - Module name complete with '.so'

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
