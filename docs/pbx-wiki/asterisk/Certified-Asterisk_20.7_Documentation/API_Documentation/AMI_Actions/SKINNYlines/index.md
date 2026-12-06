---
title: SKINNYlines¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SKINNYlines/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SKINNYlines

### Synopsis

List SKINNY lines (text format).

### Since

1.6.2.0

### Description

Lists Skinny lines in text format with details on current status. Linelist will follow as separate events, followed by a final event called LinelistComplete.

### Syntax

```
Action: SKINNYlines
ActionID: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
