---
title: CHECKSIPDOMAIN() - [chan_sip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Dialplan_Functions/CHECKSIPDOMAIN/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# CHECKSIPDOMAIN() - [chan\_sip]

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

This documentation was generated from Asterisk branch 20 using version GIT
