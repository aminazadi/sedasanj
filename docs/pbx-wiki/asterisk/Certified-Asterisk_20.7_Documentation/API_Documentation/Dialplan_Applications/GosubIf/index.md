---
title: GosubIf()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/GosubIf/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GosubIf()

### Synopsis

Conditionally jump to label, saving return address.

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

- [Dialplan Applications Gosub](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Gosub)
- [Dialplan Applications Return](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Return)
- [Dialplan Applications MacroIf](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/MacroIf)
- [Dialplan Functions IF](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/IF)
- [Dialplan Applications GotoIf](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/GotoIf)
- [Dialplan Applications Goto](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Goto)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
