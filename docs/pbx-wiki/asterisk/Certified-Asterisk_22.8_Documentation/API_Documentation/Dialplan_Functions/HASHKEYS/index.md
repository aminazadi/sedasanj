---
title: HASHKEYS()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/HASHKEYS/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# HASHKEYS()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
