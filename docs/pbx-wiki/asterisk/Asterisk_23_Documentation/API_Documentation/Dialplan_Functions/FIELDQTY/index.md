---
title: FIELDQTY() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/FIELDQTY/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FIELDQTY() - [func\_strings]

### Synopsis

Count the fields with an arbitrary delimiter

### Since

1.2.0

### Description

The delimiter may be specified as a special or extended ASCII character, by encoding it. The characters '\n', '\r', and '\t' are all recognized as the newline, carriage return, and tab characters, respectively. Also, octal and hexadecimal specifications are recognized by the patterns '\0nnn' and '\xHH', respectively. For example, if you wanted to encode a comma as the delimiter, you could use either '\054' or '\x2C'.

Example: Prints 3

```
exten => s,1,Set(example=ex-amp-le)
same => n,NoOp(${FIELDQTY(example,-)})
```

### Syntax

```
FIELDQTY(varname,delim)
```

##### Arguments

- `varname`
- `delim`

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
