---
title: EndpointList - [res_pjsip]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/EndpointList/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EndpointList - [res\_pjsip]

### Synopsis

Provide details about a contact's status.

### Since

12.0.0

### Syntax

```
Event: EndpointList
ObjectType: <value>
ObjectName: <value>
Transport: <value>
Aor: <value>
Auths: <value>
OutboundAuths: <value>
DeviceState: <value>
ActiveChannels: <value>
Contacts: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'endpoint'.
- `ObjectName` - The name of this object.
- `Transport` - The transport configurations associated with this endpoint.
- `Aor` - The aor configurations associated with this endpoint.
- `Auths` - The inbound authentication configurations associated with this endpoint.
- `OutboundAuths` - The outbound authentication configurations associated with this endpoint.
- `DeviceState` - The aggregate device state for this endpoint.
- `ActiveChannels` - The number of active channels associated with this endpoint.
- `Contacts` - A comma-separated list of contacts associated with this AoR.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
