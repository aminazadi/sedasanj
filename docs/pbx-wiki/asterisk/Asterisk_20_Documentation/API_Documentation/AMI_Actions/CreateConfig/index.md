---
title: CreateConfig - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/CreateConfig/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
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

- [AMI Actions GetConfig](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/GetConfig)
- [AMI Actions GetConfigJSON](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/GetConfigJSON)
- [AMI Actions UpdateConfig](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/UpdateConfig)
- [AMI Actions ListCategories](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/ListCategories)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
