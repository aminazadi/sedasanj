---
title: STRREPLACE() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/STRREPLACE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# STRREPLACE() - [func\_strings]

### Synopsis

Replace instances of a substring within a string with another string.

### Since

10.0.0

### Description

Searches for all instances of the *find-string* in provided variable and replaces them with *replace-string*. If *replace-string* is an empty string, this will effectively delete that substring. If *max-replacements* is specified, this function will stop after performing replacements *max-replacements* times.

Note

The replacement only occurs in the output. The original variable is not altered.

### Syntax

```
STRREPLACE(varname,find-string[,replace-string[,max-replacements]])
```

##### Arguments

- `varname`
- `find-string`
- `replace-string`
- `max-replacements`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
