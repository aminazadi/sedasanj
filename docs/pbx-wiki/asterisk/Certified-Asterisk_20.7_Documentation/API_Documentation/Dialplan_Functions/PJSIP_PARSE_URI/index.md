---
title: PJSIP_PARSE_URI()¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Dialplan_Functions/PJSIP_PARSE_URI/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_PARSE\_URI()

### Synopsis

Parse an uri and return a type part of the URI.

### Since

13.24.0, 16.1.0, 17.0.0

### Description

Parse an URI and return a specified part of the URI.

### Syntax

```
PJSIP_PARSE_URI(uri,type)
```

##### Arguments

- `uri` - URI to parse
- `type` - The 'type' parameter specifies which URI part to read

  - `display` - Display name.
  - `scheme` - URI scheme.
  - `user` - User part.
  - `passwd` - Password part.
  - `host` - Host part.
  - `port` - Port number, or zero.
  - `user_param` - User parameter.
  - `method_param` - Method parameter.
  - `transport_param` - Transport parameter.
  - `ttl_param` - TTL param, or -1.
  - `lr_param` - Loose routing param, or zero.
  - `maddr_param` - Maddr param.

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
