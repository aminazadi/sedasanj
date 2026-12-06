---
title: SIPqualifypeer - [chan_sip]¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/AMI_Actions/SIPqualifypeer/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SIPqualifypeer - [chan\_sip]

### Synopsis

Qualify SIP peers.

### Since

1.6.1.0

### Description

Qualify a SIP peer.

### Syntax

```
Action: SIPqualifypeer
ActionID: <value>
Peer: <value>
```

##### Arguments

- `ActionID` - ActionID for this transaction. Will be returned.
- `Peer` - The peer name you want to qualify.

### See Also

- [AMI Events SIPQualifyPeerDone](/Asterisk_20_Documentation/API_Documentation/AMI_Events/SIPQualifyPeerDone)

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
