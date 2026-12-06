---
title: Reload()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Reload/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Reload()

### Synopsis

Reloads an Asterisk module, blocking the channel until the reload has completed.

### Since

16.20.0, 18.6.0, 19.0.0

### Description

Reloads the specified (or all) Asterisk modules and reports success or failure. Success is determined by each individual module, and if all reloads are successful, that is considered an aggregate success. If multiple modules are specified and any module fails, then FAILURE will be returned. It is still possible that other modules did successfully reload, however.

Sets **RELOADSTATUS** to one of the following values:

- `RELOADSTATUS`

  - `SUCCESS` - Specified module(s) reloaded successfully.
  - `FAILURE` - Some or all of the specified modules failed to reload.

### Syntax

```
Reload([module])
```

##### Arguments

- `module` - The full name(s) of the target module(s) or resource(s) to reload. If omitted, everything will be reloaded.  
   The full names MUST be specified (e.g. 'chan\_iax2' to reload IAX2 or 'pbx\_config' to reload the dialplan.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
