---
title: Registry - [builtin]¶
source: https://docs.asterisk.org/Asterisk_24_Documentation/API_Documentation/AMI_Events/Registry/
system: asterisk
component: Asterisk_24_Documentation
version: '24'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Registry - [builtin]

### Synopsis

Raised when an outbound registration completes.

### Since

12.0.0

### Syntax

```
Event: Registry
ChannelType: <value>
Username: <value>
Domain: <value>
Status: <value>
Cause: <value>
```

##### Arguments

- `ChannelType` - The type of channel that was registered (or not).
- `Username` - The username portion of the registration.
- `Domain` - The address portion of the registration.
- `Status` - The status of the registration request.

  - `Registered`
  - `Unregistered`
  - `Rejected`
  - `Failed`
- `Cause` - What caused the rejection of the request, if available.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 24 using version GIT
