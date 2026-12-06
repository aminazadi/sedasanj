---
title: EXEC¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AGI_Commands/exec/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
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

- [Dialplan Applications AGI](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/AGI)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
