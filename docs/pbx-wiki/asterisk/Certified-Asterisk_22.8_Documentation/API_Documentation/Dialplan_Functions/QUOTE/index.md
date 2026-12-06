---
title: QUOTE()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/QUOTE/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# QUOTE()

### Synopsis

Quotes a given string, escaping embedded quotes as necessary

### Since

1.4.0

### Description

Example: ${QUOTE(ab"c"de)} will return ""ab\"c\"de""

### Syntax

```
QUOTE(string)
```

##### Arguments

- `string`

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
