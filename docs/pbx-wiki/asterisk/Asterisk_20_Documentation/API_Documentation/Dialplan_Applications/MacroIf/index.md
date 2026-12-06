---
title: MacroIf() - [app_macro]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MacroIf/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MacroIf() - [app\_macro]

### Synopsis

Conditional Macro implementation.

### Description

Executes macro defined in *macroiftrue* if *expr* is true (otherwise *macroiffalse* if provided)

Arguments and return values as in application Macro()

Warning

Use of the application 'WaitExten' within a macro will not function as expected. Please use the 'Read' application in order to read DTMF from a channel currently executing a macro.

### Syntax

```
MacroIf(expr?macroiftrue:[macroiffalse])
```

##### Arguments

- `expr`
- `destination`

  - `macroiftrue` **required**

    - `macroiftrue` **required**
    - `arg1[arg1...]`
  - `macroiffalse`

    - `macroiffalse` **required**
    - `arg1[arg1...]`

### See Also

- [Dialplan Applications GotoIf](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/GotoIf)
- [Dialplan Applications GosubIf](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/GosubIf)
- [Dialplan Functions IF](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/IF)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
