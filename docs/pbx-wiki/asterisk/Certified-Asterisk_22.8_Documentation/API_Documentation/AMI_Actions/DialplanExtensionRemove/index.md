---
title: DialplanExtensionRemove¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/DialplanExtensionRemove/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# DialplanExtensionRemove

### Synopsis

Remove an extension from the dialplan

### Since

13.0.0

### Description

### Syntax

```
Action: DialplanExtensionRemove
ActionID: <value>
Context: <value>
Extension: <value>
[Priority: <value>]
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Context` - Context of the extension being removed
- `Extension` - Name of the extension being removed (may include callerid match by separating with '/')
- `Priority` - If provided, only remove this priority from the extension instead of all priorities in the extension.

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
