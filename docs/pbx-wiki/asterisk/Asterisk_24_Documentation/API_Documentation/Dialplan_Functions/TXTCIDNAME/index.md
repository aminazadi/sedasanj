---
title: TXTCIDNAME() - [func_enum]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/TXTCIDNAME/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TXTCIDNAME() - [func\_enum]

### Synopsis

TXTCIDNAME looks up a caller name via DNS.

### Since

1.2.0

### Description

This function looks up the given phone number in DNS to retrieve the caller id name. The result will either be blank or be the value found in the TXT record in DNS.

### Syntax

```
TXTCIDNAME(number,zone-suffix)
```

##### Arguments

- `number`
- `zone-suffix` - If no *zone-suffix* is given, the default will be 'e164.arpa'

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
