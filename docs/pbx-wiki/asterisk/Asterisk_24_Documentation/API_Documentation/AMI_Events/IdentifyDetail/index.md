---
title: IdentifyDetail - [res_pjsip]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/IdentifyDetail/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IdentifyDetail - [res\_pjsip]

### Synopsis

Provide details about an identify section.

### Since

13.20.0, 15.3.0

### Syntax

```
Event: IdentifyDetail
ObjectType: <value>
ObjectName: <value>
Endpoint: <value>
SrvLookups: <value>
Match: <value>
MatchHeader: <value>
MatchRequestUri: <value>
EndpointName: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'identify'.
- `ObjectName` - The name of this object.
- `Endpoint` - Name of endpoint identified
- `SrvLookups` - Perform SRV lookups for provided hostnames.
- `Match` - IP addresses or networks to match against.
- `MatchHeader` - Header/value pair to match against.
- `MatchRequestUri` - Request URI to match against.
- `EndpointName` - The name of the endpoint associated with this information.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
