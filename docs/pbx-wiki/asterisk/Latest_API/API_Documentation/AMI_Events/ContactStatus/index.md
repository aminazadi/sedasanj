---
title: ContactStatus - [builtin]¶
source: https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Events/ContactStatus/
system: asterisk
component: Latest_API
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ContactStatus - [builtin]

### Synopsis

Raised when the state of a contact changes.

### Since

13.5.0

### Syntax

```
Event: ContactStatus
URI: <value>
ContactStatus: <value>
AOR: <value>
EndpointName: <value>
RoundtripUsec: <value>
```

##### Arguments

- `URI` - This contact's URI.
- `ContactStatus` - New status of the contact.

  - `Unknown`
  - `Unreachable`
  - `Reachable`
  - `Unqualified`
  - `Removed`
  - `Updated`
- `AOR` - The name of the associated aor.
- `EndpointName` - The name of the associated endpoint.
- `RoundtripUsec` - The RTT measured during the last qualify.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
