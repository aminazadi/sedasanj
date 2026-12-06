---
title: Gosub() - [app_stack]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Gosub/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Gosub() - [app\_stack]

### Synopsis

Jump to label, saving return address.

### Since

1.2.0

### Description

Jumps to the label specified, saving the return address.

### Syntax

```
Gosub([[context,]extension,]priority[(arg1,[...][argN]]))
```

##### Arguments

- `context`
- `extension`
- `priority`

  - `arg1[,arg1...]` **required**
  - `argN`

### See Also

- [Dialplan Applications GosubIf](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/GosubIf)
- [Dialplan Applications Macro](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Macro)
- [Dialplan Applications Goto](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Goto)
- [Dialplan Applications Return](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/Return)
- [Dialplan Applications StackPop](/Asterisk_20_Documentation/API_Documentation/Dialplan_Applications/StackPop)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
