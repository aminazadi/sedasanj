---
title: ENUMQUERY()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/ENUMQUERY/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ENUMQUERY()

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

This documentation was generated from Asterisk branch certified/22.8 using version GIT
