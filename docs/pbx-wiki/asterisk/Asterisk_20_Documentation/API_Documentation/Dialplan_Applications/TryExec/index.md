---
title: TryExec() - [app_exec]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/TryExec/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TryExec() - [app\_exec]

### Synopsis

Executes dialplan application, always returning.

### Since

1.4.0

### Description

Allows an arbitrary application to be invoked even when not hard coded into the dialplan. To invoke external applications see the application System. Always returns to the dialplan. The channel variable TRYSTATUS will be set to one of:

- `TRYSTATUS`

  - `SUCCESS` - If the application returned zero.
  - `FAILED` - If the application returned non-zero.
  - `NOAPP` - If the application was not found or was not specified.

### Syntax

```
TryExec(appname(arguments))
```

##### Arguments

- `appname`

  - `arguments` **required**

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
