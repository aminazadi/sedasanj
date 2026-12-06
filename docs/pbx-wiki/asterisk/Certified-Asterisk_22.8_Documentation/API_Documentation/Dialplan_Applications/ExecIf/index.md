---
title: ExecIf()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ExecIf/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ExecIf()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
