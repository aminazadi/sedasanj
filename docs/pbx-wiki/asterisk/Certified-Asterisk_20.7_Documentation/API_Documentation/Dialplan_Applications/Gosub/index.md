---
title: Gosub()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Gosub/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Gosub()

### Synopsis

Jump to label, saving return address.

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

- [Dialplan Applications GosubIf](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/GosubIf)
- [Dialplan Applications Macro](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Macro)
- [Dialplan Applications Goto](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Goto)
- [Dialplan Applications Return](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/Return)
- [Dialplan Applications StackPop](/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Applications/StackPop)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
