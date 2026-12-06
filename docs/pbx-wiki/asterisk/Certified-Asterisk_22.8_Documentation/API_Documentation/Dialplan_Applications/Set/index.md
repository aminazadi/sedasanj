---
title: Set()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Set/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Set()

### Synopsis

Set channel variable or function value.

### Since

13.8.0

### Description

This function can be used to set the value of channel variables or dialplan functions. When setting variables, if the variable name is prefixed with '\_', the variable will be inherited into channels created from the current channel. If the variable name is prefixed with '\_\_', the variable will be inherited into channels created from the current channel and all children channels.

Note

If (and only if), in */etc/asterisk/asterisk.conf*, you have a '[compat]' category, and you have 'app\_set = 1.4' under that, then the behavior of this app changes, and strips surrounding quotes from the right hand side as it did previously in 1.4. The advantages of not stripping out quoting, and not caring about the separator characters (comma and vertical bar) were sufficient to make these changes in 1.6. Confusion about how many backslashes would be needed to properly protect separators and quotes in various database access strings has been greatly reduced by these changes.

### Syntax

```
Set(name=value)
```

##### Arguments

- `name`
- `value`

### See Also

- [Dialplan Applications MSet](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/MSet)
- [Dialplan Functions GLOBAL](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/GLOBAL)
- [Dialplan Functions SET](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SET)
- [Dialplan Functions ENV](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/ENV)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
