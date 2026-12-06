---
title: FILTER()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/FILTER/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FILTER()

### Synopsis

Filter the string to include only the allowed characters

### Since

1.2.40

### Description

Permits all characters listed in *allowed-chars*, filtering all others outs. In addition to literally listing the characters, you may also use ranges of characters (delimited by a '-'

Hexadecimal characters started with a '\x'(i.e. \x20)

Octal characters started with a '\0' (i.e. \040)

Also '\t','\n' and '\r' are recognized.

Note

If you want the '-' character it needs to be prefixed with a '\'

### Syntax

```
FILTER(allowed-chars,string)
```

##### Arguments

- `allowed-chars`
- `string`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
