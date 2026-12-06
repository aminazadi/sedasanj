---
title: InvalidPassword¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/AMI_Events/InvalidPassword/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# InvalidPassword

### Synopsis

Raised when a request provides an invalid password during an authentication attempt.

### Since

12.1.0

### Syntax

```
Event: InvalidPassword
EventTV: <value>
Severity: <value>
Service: <value>
EventVersion: <value>
AccountID: <value>
SessionID: <value>
LocalAddress: <value>
RemoteAddress: <value>
[Module: <value>]
[SessionTV: <value>]
[Challenge: <value>]
[ReceivedChallenge: <value>]
[ReceivedHash: <value>]
```

##### Arguments

- `EventTV` - The time the event was detected.
- `Severity` - A relative severity of the security event.

  - `Informational`
  - `Error`
- `Service` - The Asterisk service that raised the security event.
- `EventVersion` - The version of this event.
- `AccountID` - The Service account associated with the security event notification.
- `SessionID` - A unique identifier for the session in the service that raised the event.
- `LocalAddress` - The address of the Asterisk service that raised the security event.
- `RemoteAddress` - The remote address of the entity that caused the security event to be raised.
- `Module` - If available, the name of the module that raised the event.
- `SessionTV` - The timestamp reported by the session.
- `Challenge` - The challenge that was sent.
- `ReceivedChallenge` - The challenge that was received.
- `ReceivedHash` - The hash that was received.

### Class

SECURITY

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
