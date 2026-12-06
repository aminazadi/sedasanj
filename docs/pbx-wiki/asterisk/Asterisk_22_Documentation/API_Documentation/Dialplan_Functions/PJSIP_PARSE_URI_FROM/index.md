---
title: PJSIP_PARSE_URI_FROM() - [chan_pjsip]¶
source: https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/PJSIP_PARSE_URI_FROM/
system: asterisk
component: Asterisk_22_Documentation
version: '22'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_PARSE\_URI\_FROM() - [chan\_pjsip]

### Synopsis

Parse the contents of a variable as a URI and return a type part of the URI.

### Since

18.24.0, 20.9.0, 21.4.0

### Description

Parse the contents of the provided variable as a URI and return a specified part of the URI.

### Syntax

```
PJSIP_PARSE_URI_FROM(uri,type)
```

##### Arguments

- `uri` - Name of a variable that contains a URI to parse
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

This documentation was generated from Asterisk branch 22 using version GIT
