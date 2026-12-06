---
title: TXTCIDNAME()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/TXTCIDNAME/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# TXTCIDNAME()

### Synopsis

TXTCIDNAME looks up a caller name via DNS.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
