---
title: ModuleLoad - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ModuleLoad/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ModuleLoad - [builtin]

### Synopsis

Module management.

### Since

1.6.0

### Description

Loads, unloads or reloads an Asterisk module in a running system.

### Syntax

```
Action: ModuleLoad
ActionID: <value>
Module: <value>
LoadType: <value>
[Recursive: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Module` - Asterisk module name (including .so extension) or subsystem identifier:

  - `cdr`
  - `dnsmgr`
  - `extconfig`
  - `enum`
  - `acl`
  - `manager`
  - `http`
  - `logger`
  - `features`
  - `dsp`
  - `udptl`
  - `indications`
  - `cel`
  - `plc`
- `LoadType` - The operation to be done on module. Subsystem identifiers may only be reloaded.

  - `load`
  - `unload`
  - `reload`
  - `refresh` - Completely unload and load again a specified module.  
     If no module is specified for a 'reload' loadtype, all modules are reloaded.
- `Recursive` - For 'refresh' operations, attempt to recursively unload any other modules that are dependent on this module, if that would allow it to successfully unload, and load them again afterwards.

### See Also

- [AMI Actions Reload](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/Reload)
- [AMI Actions ModuleCheck](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ModuleCheck)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
