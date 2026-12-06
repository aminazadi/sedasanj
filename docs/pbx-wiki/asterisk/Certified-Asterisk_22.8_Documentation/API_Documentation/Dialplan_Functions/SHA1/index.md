---
title: SHA1()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SHA1/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SHA1()

### Synopsis

Computes a SHA1 digest.

### Since

1.4.0

### Description

Generate a SHA1 digest via the SHA1 algorythm.

Example: Set sha1hash variable to SHA1 hash of junky

```
exten => s,1,Set(sha1hash=${SHA1(junky)})
```

The example above sets the asterisk variable sha1hash to the string '60fa5675b9303eb62f99a9cd47f9f5837d18f9a0' which is known as its hash  

### Syntax

```
SHA1(data)
```

##### Arguments

- `data` - Input string

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
