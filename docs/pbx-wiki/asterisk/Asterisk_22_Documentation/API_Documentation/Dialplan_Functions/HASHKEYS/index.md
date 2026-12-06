---
title: HASHKEYS() - [func_strings]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/HASHKEYS/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HASHKEYS() - [func\_strings]

### Synopsis

Retrieve the keys of the HASH() function.

### Since

1.6.0

### Description

Returns a comma-delimited list of the current keys of the associative array defined by the HASH() function. Note that if you iterate over the keys of the result, adding keys during iteration will cause the result of the HASHKEYS() function to change.

### Syntax

```
HASHKEYS(hashname)
```

##### Arguments

- `hashname`

### Generated Version

This documentation was generated from Asterisk branch 22 using version GIT
