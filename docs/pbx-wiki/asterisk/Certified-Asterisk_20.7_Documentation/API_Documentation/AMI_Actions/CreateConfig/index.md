---
title: CreateConfig¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/CreateConfig/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CreateConfig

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

- [AMI Actions GetConfig](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/GetConfig)
- [AMI Actions GetConfigJSON](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/GetConfigJSON)
- [AMI Actions UpdateConfig](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/UpdateConfig)
- [AMI Actions ListCategories](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ListCategories)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
