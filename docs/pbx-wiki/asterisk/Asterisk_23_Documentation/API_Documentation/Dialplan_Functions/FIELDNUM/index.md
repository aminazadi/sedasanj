---
title: FIELDNUM() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/FIELDNUM/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FIELDNUM() - [func\_strings]

### Synopsis

Return the 1-based offset of a field in a list

### Since

10.0.0

### Description

Search the variable named *varname* for the string *value* delimited by *delim* and return a 1-based offset as to its location. If not found or an error occurred, return '0'.

The delimiter may be specified as a special or extended ASCII character, by encoding it. The characters '\n', '\r', and '\t' are all recognized as the newline, carriage return, and tab characters, respectively. Also, octal and hexadecimal specifications are recognized by the patterns '\0nnn' and '\xHH', respectively. For example, if you wanted to encode a comma as the delimiter, you could use either '\054' or '\x2C'.

Example: Prints 2

```
exten => s,1,Set(example=ex-amp-le)
same => n,NoOp(${FIELDNUM(example,-,amp)})
```

### Syntax

```
FIELDNUM(varname,delim,value)
```

##### Arguments

- `varname`
- `delim`
- `value`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
