---
title: ENUMQUERY() - [func_enum]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/ENUMQUERY/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ENUMQUERY() - [func\_enum]

### Synopsis

Initiate an ENUM query.

### Since

1.6.0

### Description

This will do a ENUM lookup of the given phone number.

### Syntax

```
ENUMQUERY(number,method-type,zone-suffix)
```

##### Arguments

- `number`
- `method-type` - If no *method-type* is given, the default will be 'pjsip'.
- `zone-suffix` - If no *zone-suffix* is given, the default will be 'e164.arpa'

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
