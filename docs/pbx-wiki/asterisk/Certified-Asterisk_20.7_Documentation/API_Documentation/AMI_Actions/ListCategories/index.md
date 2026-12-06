---
title: ListCategories¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/ListCategories/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ListCategories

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

- [AMI Actions GetConfig](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/GetConfig)
- [AMI Actions GetConfigJSON](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/GetConfigJSON)
- [AMI Actions UpdateConfig](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/UpdateConfig)
- [AMI Actions CreateConfig](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/CreateConfig)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
