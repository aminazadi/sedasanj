---
title: CHECKSIPDOMAIN()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/CHECKSIPDOMAIN/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CHECKSIPDOMAIN()

### Synopsis

Checks if domain is a local domain.

### Description

This function checks if the *domain* in the argument is configured as a local SIP domain that this Asterisk server is configured to handle. Returns the domain name if it is locally handled, otherwise an empty string. Check the 'domain=' configuration in *sip.conf*.

### Syntax

```
CHECKSIPDOMAIN(domain)
```

##### Arguments

- `domain`

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
