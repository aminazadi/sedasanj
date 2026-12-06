---
title: PRIDebugFileSet - [chan_dahdi]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/PRIDebugFileSet/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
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

This documentation was generated from Asterisk branch 20 using version GIT
