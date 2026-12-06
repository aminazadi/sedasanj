---
title: CSV_QUOTE() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/CSV_QUOTE/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CSV\_QUOTE() - [func\_strings]

### Synopsis

Quotes a given string for use in a CSV file, escaping embedded quotes as necessary

### Since

1.8.0

### Description

Example: ${CSV\_QUOTE("a,b" 123)} will return """a,b"" 123"

### Syntax

```
CSV_QUOTE(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
