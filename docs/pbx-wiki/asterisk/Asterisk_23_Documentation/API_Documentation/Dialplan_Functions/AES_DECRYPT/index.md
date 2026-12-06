---
title: AES_DECRYPT() - [func_aes]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/AES_DECRYPT/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# AES\_DECRYPT() - [func\_aes]

### Synopsis

Decrypt a string encoded in base64 with AES given a 16 character key.

### Since

1.6.1.0

### Description

Returns the plain text string.

### Syntax

```
AES_DECRYPT(key,string)
```

##### Arguments

- `key` - AES Key
- `string` - Input string.

### See Also

- [Dialplan Functions AES\_ENCRYPT](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/AES_ENCRYPT)
- [Dialplan Functions BASE64\_ENCODE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/BASE64_ENCODE)
- [Dialplan Functions BASE64\_DECODE](/Asterisk_23_Documentation/API_Documentation/Dialplan_Functions/BASE64_DECODE)

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
