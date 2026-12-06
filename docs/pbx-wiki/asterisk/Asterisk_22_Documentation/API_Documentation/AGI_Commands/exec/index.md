---
title: EXEC¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AGI_Commands/exec/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EXEC

### Synopsis

Executes a given Application

### Since

0.4.0

### Description

Executes *application* with given *options*.

Returns whatever the *application* returns, or '-2' on failure to find *application*.

Note

exec does not evaluate dialplan functions and variables unless it is explicitly enabled by setting the **AGIEXECFULL** variable to 'yes'.

### Syntax

```
EXEC APPLICATION OPTIONS
```

##### Arguments

- `application`
- `options`

### See Also

- [Dialplan Applications AGI](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
