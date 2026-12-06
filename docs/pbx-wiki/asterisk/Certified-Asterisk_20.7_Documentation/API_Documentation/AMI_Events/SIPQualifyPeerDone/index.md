---
title: SIPQualifyPeerDone¶
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Events/SIPQualifyPeerDone/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SIPQualifyPeerDone

### Synopsis

Raised when SIPQualifyPeer has finished qualifying the specified peer.

### Syntax

```
Event: SIPQualifyPeerDone
Peer: <value>
ActionID: <value>
```

##### Arguments

- `Peer` - The name of the peer.
- `ActionID` - This is only included if an ActionID Header was sent with the action request, in which case it will be that ActionID.

### Class

CALL

### See Also

- [AMI Actions SIPqualifypeer](/Certified-Asterisk_20.7_Documentation/API_Documentation/AMI_Actions/SIPqualifypeer)

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
