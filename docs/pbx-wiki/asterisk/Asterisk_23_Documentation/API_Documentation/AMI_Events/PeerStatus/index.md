---
title: PeerStatus - [builtin]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/AMI_Events/PeerStatus/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# PeerStatus - [builtin]

### Synopsis

Raised when the state of a peer changes.

### Since

12.0.0

### Syntax

```
Event: PeerStatus
ChannelType: <value>
Peer: <value>
PeerStatus: <value>
Cause: <value>
Address: <value>
Port: <value>
Time: <value>
```

##### Arguments

- `ChannelType` - The channel technology of the peer.
- `Peer` - The name of the peer (including channel technology).
- `PeerStatus` - New status of the peer.

  - `Unknown`
  - `Registered`
  - `Unregistered`
  - `Rejected`
  - `Lagged`
- `Cause` - The reason the status has changed.
- `Address` - New address of the peer.
- `Port` - New port for the peer.
- `Time` - Time it takes to reach the peer and receive a response.

### Class

SYSTEM

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
