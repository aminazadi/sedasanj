---
title: AST_SORCERY() - [func_sorcery]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/AST_SORCERY/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AST\_SORCERY() - [func\_sorcery]

### Synopsis

Get a field from a sorcery object

### Since

12.2.0

### Description

### Syntax

```
AST_SORCERY(module_name,object_type,object_id,field_name[,retrieval_method[,retrieval_details]])
```

##### Arguments

- `module_name` - The name of the module owning the sorcery instance.
- `object_type` - The type of object to query.
- `object_id` - The id of the object to query.
- `field_name` - The name of the field.
- `retrieval_method` - Fields that have multiple occurrences may be retrieved in two ways.

  - `concat` - Returns all matching fields concatenated in a single string separated by *separator* which defaults to ','.
  - `single` - Returns the nth occurrence of the field as specified by *occurrence\_number* which defaults to '1'.  
     The default is 'concat' with separator ','.
- `retrieval_details` - Specifies either the separator for 'concat' or the occurrence number for 'single'.

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
