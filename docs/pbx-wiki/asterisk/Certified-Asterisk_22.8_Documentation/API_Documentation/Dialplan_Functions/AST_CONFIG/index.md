---
title: AST_CONFIG()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/AST_CONFIG/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AST\_CONFIG()

### Synopsis

Retrieve a variable from a configuration file.

### Since

1.6.1.0

### Description

This function reads a variable from an Asterisk configuration file.

### Syntax

```
AST_CONFIG(config_file,category,variable_name[,index])
```

##### Arguments

- `config_file`
- `category`
- `variable_name`
- `index` - If there are multiple variables with the same name, you can specify '0' for the first item (default), '-1' for the last item, or any other number for that specific item. '-1' is useful when the variable is derived from a template and you want the effective value (the last occurrence), not the value from the template (the first occurrence).

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
