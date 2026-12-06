---
title: BlindTransfer¶
source: https://docs.asterisk.org/Asterisk_21_Documentation/API_Documentation/AMI_Actions/BlindTransfer/
system: asterisk
component: Asterisk_21_Documentation
version: '21'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# BlindTransfer

### Synopsis

Blind transfer channel(s) to the given destination

### Since

12.0.0

### Description

Redirect all channels currently bridged to the specified channel to the specified destination.

### Syntax

```
Action: BlindTransfer
Channel: <value>
Context: <value>
Exten: <value>
```

##### Arguments

- `Channel`
- `Context`
- `Exten`

### See Also

- [AMI Actions Redirect](/Asterisk_21_Documentation/API_Documentation/AMI_Actions/Redirect)
- [AMI Events BlindTransfer](/Asterisk_21_Documentation/API_Documentation/AMI_Events/BlindTransfer)

### Generated Version

This documentation was generated from Asterisk branch 21 using version GIT
