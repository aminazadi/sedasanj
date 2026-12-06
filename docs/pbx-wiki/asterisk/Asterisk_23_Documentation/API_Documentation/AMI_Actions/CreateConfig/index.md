---
title: CreateConfig - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Actions/CreateConfig/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CreateConfig - [builtin]

### Synopsis

Creates an empty file in the configuration directory.

### Since

1.6.0

### Description

This action will create an empty file in the configuration directory. This action is intended to be used before an UpdateConfig action.

### Syntax

```
Action: CreateConfig
ActionID: <value>
Filename: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Filename` - The configuration filename to create (e.g. *foo.conf*).

### See Also

- [AMI Actions GetConfig](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/GetConfig)
- [AMI Actions GetConfigJSON](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/GetConfigJSON)
- [AMI Actions UpdateConfig](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/UpdateConfig)
- [AMI Actions ListCategories](/Asterisk_23_Documentation/API_Documentation/AMI_Actions/ListCategories)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
