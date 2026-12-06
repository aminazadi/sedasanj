---
title: REPLACE() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/REPLACE/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# REPLACE() - [func\_strings]

### Synopsis

Replace a set of characters in a given string with another character.

### Since

1.8.0

### Description

Iterates through a string replacing all the *find-chars* with *replace-char*. *replace-char* may be either empty or contain one character. If empty, all *find-chars* will be deleted from the output.

Note

The replacement only occurs in the output. The original variable is not altered.

### Syntax

```
REPLACE(varname,find-chars[,replace-char])
```

##### Arguments

- `varname`
- `find-chars`
- `replace-char`

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
