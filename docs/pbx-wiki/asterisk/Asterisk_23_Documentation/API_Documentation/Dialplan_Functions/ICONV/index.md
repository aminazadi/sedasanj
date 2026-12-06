---
title: ICONV() - [func_iconv]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/ICONV/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ICONV() - [func\_iconv]

### Synopsis

Converts charsets of strings.

### Since

1.6.0

### Description

Converts string from *in-charset* into *out-charset*. For available charsets, use 'iconv -l' on your shell command line.

Note

Due to limitations within the API, ICONV will not currently work with charsets with embedded NULLs. If found, the string will terminate.

### Syntax

```
ICONV(in-charset,out-charset,string)
```

##### Arguments

- `in-charset` - Input charset
- `out-charset` - Output charset
- `string` - String to convert, from *in-charset* to *out-charset*

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
