---
title: QueueRule - [app_queue]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/AMI_Actions/QueueRule/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QueueRule - [app\_queue]

### Synopsis

Queue Rules.

### Since

1.6.0

### Description

List queue rules defined in queuerules.conf

### Syntax

```
Action: QueueRule
ActionID: <value>
Rule: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Rule` - The name of the rule in queuerules.conf whose contents to list.

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
