---
title: PJSIP_DIAL_CONTACTS() - [chan_pjsip]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/Dialplan_Functions/PJSIP_DIAL_CONTACTS/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PJSIP\_DIAL\_CONTACTS() - [chan\_pjsip]

### Synopsis

Return a dial string for dialing all contacts on an AOR.

### Since

12.0.0

### Description

Returns a properly formatted dial string for dialing all contacts on an AOR.

### Syntax

```
PJSIP_DIAL_CONTACTS(endpoint[,aor[,request_user]])
```

##### Arguments

- `endpoint` - Name of the endpoint
- `aor` - Name of an AOR to use, if not specified the configured AORs on the endpoint are used
- `request_user` - Optional request user to use in the request URI

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
