---
title: GosubIf() - [app_stack]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/GosubIf/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GosubIf() - [app\_stack]

### Synopsis

Conditionally jump to label, saving return address.

### Since

1.2.0

### Description

If the condition is true, then jump to labeliftrue. If false, jumps to labeliffalse, if specified. In either case, a jump saves the return point in the dialplan, to be returned to with a Return.

### Syntax

```
GosubIf(condition?[labeliftrue:[labeliffalse]])
```

##### Arguments

- `condition`
- `destination`

  - `labeliftrue (params )` - Continue at *labeliftrue* if the condition is true. Takes the form similar to Goto() of [[context,]extension,]priority.

    - `arg1[arg1...]` **required**
    - `argN`
  - `labeliffalse (params )` - Continue at *labeliffalse* if the condition is false. Takes the form similar to Goto() of [[context,]extension,]priority.

    - `arg1[arg1...]` **required**
    - `argN`

### See Also

- [Dialplan Applications Gosub](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications Return](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Return)
- [Dialplan Functions IF](/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/IF)
- [Dialplan Applications GotoIf](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/GotoIf)
- [Dialplan Applications Goto](/Asterisk_22_Documentation/API_Documentation/Dialplan_Applications/Goto)

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
