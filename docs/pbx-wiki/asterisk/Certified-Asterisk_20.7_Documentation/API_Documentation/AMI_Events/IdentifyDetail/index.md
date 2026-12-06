---
title: IdentifyDetail¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/IdentifyDetail/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# IdentifyDetail

### Synopsis

Provide details about an identify section.

### Syntax

```
Event: IdentifyDetail
ObjectType: <value>
ObjectName: <value>
Endpoint: <value>
SrvLookups: <value>
Match: <value>
MatchHeader: <value>
EndpointName: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'identify'.
- `ObjectName` - The name of this object.
- `Endpoint` - Name of endpoint identified
- `SrvLookups` - Perform SRV lookups for provided hostnames.
- `Match` - IP addresses or networks to match against.
- `MatchHeader` - Header/value pair to match against.
- `EndpointName` - The name of the endpoint associated with this information.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
