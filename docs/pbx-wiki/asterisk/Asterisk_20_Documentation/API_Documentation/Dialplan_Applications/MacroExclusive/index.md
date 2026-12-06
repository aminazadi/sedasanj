---
title: MacroExclusive() - [app_macro]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/MacroExclusive/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# MacroExclusive() - [app\_macro]

### Synopsis

Exclusive Macro Implementation.

### Description

Executes macro defined in the context macro- *name*. Only one call at a time may run the macro. (we'll wait if another call is busy executing in the Macro)

Arguments and return values as in application Macro()

Warning

Use of the application 'WaitExten' within a macro will not function as expected. Please use the 'Read' application in order to read DTMF from a channel currently executing a macro.

### Syntax

```
MacroExclusive(name,[arg1,[arg2[,...]]])
```

##### Arguments

- `name` - The name of the macro
- `arg1`
- `arg2`

### See Also

- [Dialplan Applications Macro](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Macro)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
