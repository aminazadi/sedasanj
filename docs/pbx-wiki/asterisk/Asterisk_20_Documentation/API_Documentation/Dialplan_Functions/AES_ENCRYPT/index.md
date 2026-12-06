---
title: AES_ENCRYPT() - [func_aes]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/AES_ENCRYPT/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AES\_ENCRYPT() - [func\_aes]

### Synopsis

Encrypt a string with AES given a 16 character key.

### Since

1.6.1.0

### Description

Returns an AES encrypted string encoded in base64.

### Syntax

```
AES_ENCRYPT(key,string)
```

##### Arguments

- `key` - AES Key
- `string` - Input string

### See Also

- [Dialplan Functions AES\_DECRYPT](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/AES_DECRYPT)
- [Dialplan Functions BASE64\_ENCODE](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/BASE64_ENCODE)
- [Dialplan Functions BASE64\_DECODE](/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/BASE64_DECODE)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
