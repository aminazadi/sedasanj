---
title: GetConfigJSON¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/GetConfigJSON/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GetConfigJSON

### Synopsis

Retrieve configuration (JSON format).

### Since

1.6.0

### Description

This action will dump the contents of a configuration file by category and contents in JSON format or optionally by specified category only. This only makes sense to be used using rawman over the HTTP interface. In the case where a category name is non-unique, a filter may be specified to match only categories with matching variable values.

### Syntax

```
Action: GetConfigJSON
ActionID: <value>
Filename: <value>
Category: <value>
Filter: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Filename` - Configuration filename (e.g. *foo.conf*).
- `Category` - Category in configuration file.
- `Filter` - A comma separated list of *name\_regex*=*value\_regex* expressions which will cause only categories whose variables match all expressions to be considered. The special variable name 'TEMPLATES' can be used to control whether templates are included. Passing 'include' as the value will include templates along with normal categories. Passing 'restrict' as the value will restrict the operation to ONLY templates. Not specifying a 'TEMPLATES' expression results in the default behavior which is to not include templates.

### See Also

- [AMI Actions GetConfig](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/GetConfig)
- [AMI Actions UpdateConfig](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/UpdateConfig)
- [AMI Actions CreateConfig](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/CreateConfig)
- [AMI Actions ListCategories](/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Actions/ListCategories)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
