---
title: ContactList¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/ContactList/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ContactList

### Synopsis

Provide details about a contact section.

### Since

16.0.0

### Syntax

```
Event: ContactList
ObjectType: <value>
ObjectName: <value>
ViaAddr: <value>
ViaPort: <value>
QualifyTimeout: <value>
CallId: <value>
RegServer: <value>
PruneOnBoot: <value>
Path: <value>
Endpoint: <value>
AuthenticateQualify: <value>
Uri: <value>
QualifyFrequency: <value>
UserAgent: <value>
ExpirationTime: <value>
OutboundProxy: <value>
Status: <value>
RoundtripUsec: <value>
Qualify2xxOnly: <value>
```

##### Arguments

- `ObjectType` - The object's type. This will always be 'contact'.
- `ObjectName` - The name of this object.
- `ViaAddr` - IP address of the last Via header in REGISTER request. Will only appear in the event if available.
- `ViaPort` - Port number of the last Via header in REGISTER request. Will only appear in the event if available.
- `QualifyTimeout` - The elapsed time in decimal seconds after which an OPTIONS message is sent before the contact is considered unavailable.
- `CallId` - Content of the Call-ID header in REGISTER request. Will only appear in the event if available.
- `RegServer` - Asterisk Server name.
- `PruneOnBoot` - If true delete the contact on Asterisk restart/boot.
- `Path` - The Path header received on the REGISTER.
- `Endpoint` - The name of the endpoint associated with this information.
- `AuthenticateQualify` - A boolean indicating whether a qualify should be authenticated.
- `Uri` - This contact's URI.
- `QualifyFrequency` - The interval in seconds at which the contact will be qualified.
- `UserAgent` - Content of the User-Agent header in REGISTER request
- `ExpirationTime` - Absolute time that this contact is no longer valid after
- `OutboundProxy` - The contact's outbound proxy.
- `Status` - This contact's status.

  - `Reachable`
  - `Unreachable`
  - `NonQualified`
  - `Unknown`
- `RoundtripUsec` - The round trip time in microseconds.
- `Qualify2xxOnly` - A boolean indicating whether to only consider a contact available if the OPTIONS response has a 2xx status code.

### Class

COMMAND

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
