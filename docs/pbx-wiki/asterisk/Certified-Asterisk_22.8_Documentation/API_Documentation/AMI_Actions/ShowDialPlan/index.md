---
title: ShowDialPlan¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ShowDialPlan/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ShowDialPlan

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
