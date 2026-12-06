---
title: PRIDebugFileSet - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/PRIDebugFileSet/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PRIDebugFileSet - [chan\_dahdi]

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

This documentation was generated from Asterisk branch 23 using version GIT
