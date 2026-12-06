---
title: SRVQUERY()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/SRVQUERY/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SRVQUERY()

### Synopsis

Initiate an SRV query.

### Since

1.8.0

### Description

This will do an SRV lookup of the given service.

### Syntax

```
SRVQUERY(service)
```

##### Arguments

- `service` - The service for which to look up SRV records. An example would be something like '\_sip.\_udp.example.com'

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
