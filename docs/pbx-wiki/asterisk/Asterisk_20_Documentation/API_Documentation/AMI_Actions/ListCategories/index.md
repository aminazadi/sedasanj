---
title: ListCategories - [builtin]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/ListCategories/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ListCategories - [builtin]

### Synopsis

List categories in configuration file.

### Since

1.6.0

### Description

This action will dump the categories in a given file.

### Syntax

```
Action: ListCategories
ActionID: <value>
Filename: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Filename` - Configuration filename (e.g. *foo.conf*).

### See Also

- [AMI Actions GetConfig](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/GetConfig)
- [AMI Actions GetConfigJSON](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/GetConfigJSON)
- [AMI Actions UpdateConfig](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/UpdateConfig)
- [AMI Actions CreateConfig](/Asterisk_20_Documentation/API_Documentation/AMI_Actions/CreateConfig)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
