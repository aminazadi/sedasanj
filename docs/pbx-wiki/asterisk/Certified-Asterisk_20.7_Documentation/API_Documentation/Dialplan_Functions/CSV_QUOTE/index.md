---
title: CSV_QUOTE()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CSV_QUOTE/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CSV\_QUOTE()

### Synopsis

Quotes a given string for use in a CSV file, escaping embedded quotes as necessary

### Description

Example: ${CSV\_QUOTE("a,b" 123)} will return """a,b"" 123"

### Syntax

```
CSV_QUOTE(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
