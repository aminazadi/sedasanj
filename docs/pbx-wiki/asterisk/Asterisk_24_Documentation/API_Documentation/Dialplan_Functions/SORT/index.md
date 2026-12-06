---
title: SORT() - [func_cut]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/SORT/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SORT() - [func\_cut]

### Synopsis

Sorts a list of key/vals into a list of keys, based upon the vals.

### Since

1.2.0

### Description

Takes a comma-separated list of keys and values, each separated by a colon, and returns a comma-separated list of the keys, sorted by their values. Values will be evaluated as floating-point numbers.

### Syntax

```
SORT(keyval,keyvaln[,...])
```

##### Arguments

- `keyval`

  - `key1` **required**
  - `val1` **required**
- `keyvaln`

  - `key2` **required**
  - `val2` **required**

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
