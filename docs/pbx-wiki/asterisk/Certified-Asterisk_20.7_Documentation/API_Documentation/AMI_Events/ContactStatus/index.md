---
title: ContactStatus¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/ContactStatus/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ContactStatus

### Synopsis

Raised when the state of a contact changes.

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

This documentation was generated from Asterisk branch certified/20.7 using version GIT
