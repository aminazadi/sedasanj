---
title: PRIDebugFileSet¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/PRIDebugFileSet/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PRIDebugFileSet

### Synopsis

Set the file used for PRI debug message output

### Since

13.0.0

### Description

Equivalent to the CLI command "pri set debug file "

### Syntax

```
Action: PRIDebugFileSet
ActionID: <value>
File: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `File` - Path of file to write debug output.

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
