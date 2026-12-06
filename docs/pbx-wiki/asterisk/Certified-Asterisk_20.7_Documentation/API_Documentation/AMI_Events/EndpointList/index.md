---
title: EndpointList¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/EndpointList/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# EndpointList

### Synopsis

Provide details about a contact's status.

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

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
