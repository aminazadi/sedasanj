---
title: ShowDialPlan - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Actions/ShowDialPlan/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ShowDialPlan - [builtin]

### Synopsis

Show dialplan contexts and extensions

### Since

1.6.0

### Description

Show dialplan contexts and extensions. Be aware that showing the full dialplan may take a lot of capacity.

### Syntax

```
Action: ShowDialPlan
ActionID: <value>
Extension: <value>
Context: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Extension` - Show a specific extension.
- `Context` - Show a specific context.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
