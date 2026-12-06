---
title: ExecIf() - [app_exec]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/ExecIf/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExecIf() - [app\_exec]

### Synopsis

Executes dialplan application, conditionally.

### Since

1.2.0

### Description

If *expr* is true, execute and return the result of *appiftrue(args)*.

If *expr* is true, but *appiftrue* is not found, then the application will return a non-zero value.

### Syntax

```
ExecIf(expression?appiftrue:[appiffalse])
```

##### Arguments

- `expression`
- `execapp`

  - `appiftrue (*params* )` **required**

    - `args` **required**
  - `appiffalse (*params* )`

    - `args` **required**

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
