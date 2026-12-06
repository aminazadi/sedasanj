---
title: Exec()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Exec/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Exec()

### Synopsis

Executes dialplan application.

### Since

1.0.0

### Description

Allows an arbitrary application to be invoked even when not hard coded into the dialplan. If the underlying application terminates the dialplan, or if the application cannot be found, Exec will terminate the dialplan.

To invoke external applications, see the application System. If you would like to catch any error instead, see TryExec.

### Syntax

```
Exec(appname(arguments))
```

##### Arguments

- `appname` - Application name and arguments of the dialplan application to execute.

  - `arguments` **required**

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
